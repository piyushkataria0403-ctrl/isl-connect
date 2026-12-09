import argparse

def main():
    parser = argparse.ArgumentParser(description="ISL Connect experimental prototype")
    parser.add_argument("mode", choices=["hands", "speech"])
    parser.add_argument("--language", default="en-IN")
    args = parser.parse_args()
    if args.mode == "hands":
        from gesture_recognition import start_camera
        start_camera()
    else:
        from speech_recognition_module import listen
        print(listen(args.language))

if __name__ == "__main__":
    main()
