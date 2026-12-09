import argparse

def main():
    parser = argparse.ArgumentParser(description="ISL Connect experimental prototype")
    parser.add_argument("mode", choices=["hands", "speech", "shapes", "holistic", "motion"])
    parser.add_argument("--language", default="en-IN")
    args, rest = parser.parse_known_args()
    if args.mode == "speech":
        if rest:
            parser.error("Unexpected speech arguments")
        from speech_recognition_module import listen
        print(listen(args.language))
    else:
        import sys
        from importlib import import_module
        modules = {"hands": "tasks_hand_preview", "shapes": "tasks_sign_preview",
                   "holistic": "tasks_holistic_preview", "motion": "tasks_motion_preview"}
        sys.argv = [sys.argv[0], *rest]
        import_module(modules[args.mode]).main()

if __name__ == "__main__":
    main()
