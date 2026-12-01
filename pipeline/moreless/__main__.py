"""CLI della pipeline: `python -m moreless <comando>`.

    python -m moreless audit --all-cities
    python -m moreless fetch --source src-L17-cbs-wijkbuurtkaart-2024
    python -m moreless fetch --city rotterdam --source src-G02-worldcover
    python -m moreless build --city rotterdam --indicators G01,G02,G03,G06
    python -m moreless validate --release draft
    python -m moreless export --release draft
    python -m moreless regenerate --release draft
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from . import audit, config, records
from .adapters import ADAPTERS, ALL_CITIES_ADAPTERS, CITY_SCOPED_ADAPTERS, GapError
from .export import release as release_module
from .indicators import registry, store
from .paths import release_dir
from .quality import validate as validate_module


def _print(payload: Any) -> None:
    print(json.dumps(payload, indent=2, ensure_ascii=False))


def cmd_audit(args: argparse.Namespace) -> int:
    path = audit.write_csv()
    _print({"written": path, **audit.summary()})
    if args.all_cities:
        matrix = config.feasibility_config()["matrix"]
        _print({"feasibility_matrix": matrix})
    return 0


def cmd_fetch(args: argparse.Namespace) -> int:
    adapter = ADAPTERS.get(args.source)
    if adapter is None:
        _print(
            {
                "source_id": args.source,
                "status": "no_adapter",
                "detail": (
                    "Nessun adapter registrato. Le fonti con stato I richiedono "
                    "verifica manuale prima di scrivere un adapter."
                ),
                "adapters_available": sorted(ADAPTERS),
            }
        )
        return 1

    needs_city = args.source in CITY_SCOPED_ADAPTERS
    if needs_city and not args.city:
        _print(
            {
                "source_id": args.source,
                "status": "error",
                "detail": "questa fonte dipende dall'AOI di una città: indicare --city",
            }
        )
        return 1

    if args.city == "all":
        runner = ALL_CITIES_ADAPTERS.get(args.source)
        if runner is None:
            _print(
                {
                    "source_id": args.source,
                    "status": "error",
                    "detail": "--city all is not supported for this source",
                }
            )
            return 1
        try:
            _print({"status": "ok", **runner()})
        except GapError as error:
            _print(
                {
                    "source_id": error.source_id or args.source,
                    "status": "gap",
                    "missing_reason": error.reason,
                    "detail": error.detail,
                }
            )
            return 1
        return 0

    try:
        result = adapter(args.city) if needs_city else adapter()
    except GapError as error:
        _print(
            {
                "source_id": error.source_id or args.source,
                "status": "gap",
                "missing_reason": error.reason,
                "detail": error.detail,
            }
        )
        return 1
    _print({"status": "ok", **result})
    return 0


def cmd_build(args: argparse.Namespace) -> int:
    """Esegue solo gli indicatori dichiarati nel registro e con input eleggibili."""
    config.city(args.city)
    requested = (
        [item.strip() for item in args.indicators.split(",") if item.strip()]
        if args.indicators
        else [indicator.id for indicator in config.indicators()]
    )
    for indicator_id in requested:
        config.indicator(indicator_id)  # solleva su un ID inesistente

    grouped = registry.bundles_for(requested)
    skipped = [
        {
            "indicator_id": indicator_id,
            "reason": (
                "compute_not_declared"
                if registry.bundle_name(indicator_id) is None
                else "compute_not_importable"
            ),
            "missing_reason": records.infer_missing_reason(
                config.indicator(indicator_id), args.city
            ),
        }
        for indicator_id in requested
        if indicator_id not in {entry for ids in grouped.values() for entry in ids}
    ]

    computed: list[dict[str, Any]] = []
    for bundle, indicator_ids in grouped.items():
        compute = registry.get(indicator_ids[0])
        if compute is None:
            skipped.extend(
                {
                    "indicator_id": indicator_id,
                    "reason": "compute_not_importable",
                    "missing_reason": "not_applicable",
                }
                for indicator_id in indicator_ids
            )
            continue
        try:
            payload = compute(args.city, release_id=args.release)
        except GapError as error:
            skipped.extend(
                {
                    "indicator_id": indicator_id,
                    "reason": "input_not_eligible",
                    "missing_reason": error.reason,
                    "detail": error.detail,
                }
                for indicator_id in indicator_ids
            )
            continue
        saved = store.save(args.city, bundle, payload)
        computed.append(
            {
                "bundle": bundle,
                "indicator_ids": payload["indicator_ids"],
                "stored": str(saved),
                "city_records": len(payload["city_records"]),
                "cells_published": payload["qa"]["cells_published"],
                "qa": {
                    key: payload["qa"][key]
                    for key in (
                        "coverage_fraction",
                        "derived_land_km2",
                        "official_land_km2",
                        "land_delta_percent",
                    )
                    if key in payload["qa"]
                },
            }
        )

    _print(
        {
            "city_id": args.city,
            "requested": len(requested),
            "computed": computed,
            "skipped_count": len(skipped),
            "skipped_sample": skipped[:5],
            "note": (
                "Gli indicatori senza funzione dichiarata o senza input validati "
                "restano record mancanti con il loro motivo."
            ),
        }
    )
    # An indicator that has a function but could not run (missing input, not importable)
    # is a failure for the caller; one that is simply not implemented is not.
    blocked = [item for item in skipped if item["reason"] != "compute_not_declared"]
    return 1 if blocked else 0


def cmd_validate(args: argparse.Namespace) -> int:
    path = release_dir(args.release) / "records.json"
    if not path.exists():
        _print({"status": "error", "detail": f"release non trovata: {path}"})
        return 1
    record_list = json.loads(path.read_text(encoding="utf-8"))
    report = validate_module.validate_records(record_list)
    _print(report)
    return 0 if report["invalid_records"] == 0 else 1


def cmd_export(args: argparse.Namespace) -> int:
    result = release_module.build_release(args.release)
    report = validate_module.validate_records(
        json.loads((release_dir(args.release) / "records.json").read_text(encoding="utf-8"))
    )
    if report["invalid_records"]:
        _print({"status": "invalid", "validation": report})
        return 1
    _print(
        {
            "status": "ok",
            "release_dir": result["release_dir"],
            "counts": result["manifest"]["counts"],
            "missing_by_reason": result["manifest"]["missing_by_reason"],
            "layers": [layer["id"] for layer in result["manifest"]["layers"]],
        }
    )
    return 0


# Sources the release is rebuilt from, in dependency order: perimeters first, because the
# raster tiles are chosen from them. `None` means the source is not city-scoped.
REGENERATE_FETCHES: list[tuple[str, str | None]] = [
    ("src-L17-cbs-wijkbuurtkaart-2024", None),
    ("src-G10-osm-admin-boundaries", "all"),
    ("src-G02-worldcover", "all"),
]


def cmd_support(args: argparse.Namespace) -> int:
    """Support layers and city-level statistics that are not indicators of the grid: GHS-POP and CBS housing."""
    import json as _json

    from .adapters import ghspop
    from .indicators import housing_cbs, population

    if not getattr(args, "no_fetch", False):
        print(f"GHS-POP: {len(ghspop.acquire_all(progress=lambda line: print(line, file=sys.stderr, flush=True)))} tiles", file=sys.stderr)
    for city_id in config.city_ids():
        bundle = store.load(city_id, "landcover")
        if bundle is None:
            print(f"population {city_id}: no grid yet (build first)", file=sys.stderr)
            continue
        payload = population.compute(city_id, bundle)
        population.save(city_id, payload)
        print(f"population {city_id}: {payload['city_total']:,.0f} people", file=sys.stderr, flush=True)
    housing_cbs.build()
    print("housing (Rotterdam, CBS): H01, H05, H07", file=sys.stderr)
    from .adapters import ghsbuilt
    from .indicators import built

    if not getattr(args, "no_fetch", False):
        ghsbuilt.acquire_all(progress=lambda line: print(line, file=sys.stderr, flush=True))
    print(f"GHS-BUILT (M03, M04 and two support layers): {', '.join(built.build_all())}", file=sys.stderr)
    from .adapters import copdem, geofabrik
    from .indicators import landsat, network

    log = lambda line: print(line, file=sys.stderr, flush=True)  # noqa: E731
    if not getattr(args, "no_fetch", False):
        copdem.acquire_all(progress=log)
        for city_id in config.city_ids():
            geofabrik.acquire(city_id, progress=log)
    print(f"OSM networks and amenities: {', '.join(network.build_all())}", file=sys.stderr)
    print(f"Landsat surface temperature: {', '.join(landsat.build_all(progress=log))}", file=sys.stderr)
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    """Writes docs/STATUS.md from the manifest of a release."""
    from .export import status as status_module

    print(status_module.write(args.release), file=sys.stderr)
    return 0


def cmd_basemap(args: argparse.Namespace) -> int:
    """Cuts one PMTiles basemap per city from the pinned Protomaps build."""
    from . import basemap

    try:
        basemap.extract_all(progress=lambda line: print(line, file=sys.stderr, flush=True))
    except GapError as error:
        print(f"Basemap stopped: {error}", file=sys.stderr)
        return 1
    return 0


def cmd_regenerate(args: argparse.Namespace) -> int:
    """Rebuilds everything that is not in git, stopping at the first failure.

    The raw cache is immutable and checked by hash, so a second run downloads nothing it
    already has.
    """

    def step(label: str, run) -> int:
        print(f"\n== {label} ==", file=sys.stderr, flush=True)
        code = run()
        if code != 0:
            print(f"\nStopped at: {label} (exit code {code})", file=sys.stderr, flush=True)
        return code

    if not args.no_fetch:
        for source, city in REGENERATE_FETCHES:
            label = f"fetch {source}" + (f" --city {city}" if city else "")
            code = step(
                label,
                lambda source=source, city=city: cmd_fetch(
                    argparse.Namespace(source=source, city=city)
                ),
            )
            if code:
                return code

    if not args.no_fetch:
        code = step("basemap (PMTiles per city)", lambda: cmd_basemap(args))
        if code:
            return code

    indicators = ",".join(registry.declared())
    for city_id in config.city_ids():
        code = step(
            f"build {city_id}",
            lambda city_id=city_id: cmd_build(
                argparse.Namespace(city=city_id, indicators=indicators, release=args.release)
            ),
        )
        if code:
            return code

    code = step("support layers (population, CBS housing)", lambda: cmd_support(args))
    if code:
        return code

    for label, run in (
        ("export", lambda: cmd_export(argparse.Namespace(release=args.release))),
        ("validate", lambda: (cmd_validate(argparse.Namespace(release=args.release)), 0)[1]),
        ("status", lambda: cmd_status(argparse.Namespace(release=args.release))),
    ):
        code = step(f"{label} --release {args.release}", run)
        if code:
            return code
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="moreless", description="The Moreless City pipeline")
    sub = parser.add_subparsers(dest="command", required=True)

    audit_parser = sub.add_parser("audit", help="Audit del registro fonti")
    audit_parser.add_argument("--all-cities", action="store_true")
    audit_parser.set_defaults(func=cmd_audit)

    fetch_parser = sub.add_parser("fetch", help="Acquisizione di una fonte")
    fetch_parser.add_argument("--city", default=None)
    fetch_parser.add_argument("--source", required=True)
    fetch_parser.set_defaults(func=cmd_fetch)

    build_parser_ = sub.add_parser("build", help="Calcolo degli indicatori eleggibili")
    build_parser_.add_argument("--city", required=True)
    build_parser_.add_argument("--indicators", default=None)
    build_parser_.add_argument("--release", default="draft")
    build_parser_.set_defaults(func=cmd_build)

    validate_parser = sub.add_parser("validate", help="Validazione di una release")
    validate_parser.add_argument("--release", default="draft")
    validate_parser.set_defaults(func=cmd_validate)

    export_parser = sub.add_parser("export", help="Esportazione atomica della release")
    export_parser.add_argument("--release", default="draft")
    export_parser.set_defaults(func=cmd_export)

    support_parser = sub.add_parser("support", help="Population per cell (GHS-POP) and the CBS housing of Rotterdam")
    support_parser.add_argument("--no-fetch", action="store_true")
    support_parser.set_defaults(func=cmd_support)

    status_parser = sub.add_parser("status", help="Write docs/STATUS.md from the release manifest")
    status_parser.add_argument("--release", default="draft")
    status_parser.set_defaults(func=cmd_status)

    basemap_parser = sub.add_parser("basemap", help="Cut one PMTiles basemap per city (Protomaps build, pinned)")
    basemap_parser.set_defaults(func=cmd_basemap)

    regenerate_parser = sub.add_parser(
        "regenerate",
        help="Rebuild all generated data: fetch, build every city, export, validate",
    )
    regenerate_parser.add_argument("--release", default="draft")
    regenerate_parser.add_argument(
        "--no-fetch", action="store_true", help="Skip the downloads; rebuild from the raw cache"
    )
    regenerate_parser.set_defaults(func=cmd_regenerate)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
