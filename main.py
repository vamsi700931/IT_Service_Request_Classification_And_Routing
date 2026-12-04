"""Convenience entry point for the IT service request evaluation."""
import argparse
import sys


def main() -> int:
    parser = argparse.ArgumentParser(
        description="IT Service Request Classification and Routing project"
    )
    parser.add_argument(
        "--validate-golden", action="store_true",
        help="Validate the synthetic golden dataset and exit."
    )
    parser.add_argument(
        "--evaluate", action="store_true",
        help="Run the evaluation CLI (all registered prompts/models unless filtered)."
    )
    args, remaining = parser.parse_known_args()

    if args.validate_golden:
        from eval.validate_golden_cases import main as validate_main
        validate_main()
        return 0
    if args.evaluate:
        from eval.evaluate import main as evaluate_main
        sys.argv = [sys.argv[0], *remaining]
        evaluate_main()
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
