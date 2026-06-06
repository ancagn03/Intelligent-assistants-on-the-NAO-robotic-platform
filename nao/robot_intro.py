from config import NAO_IP, NAO_PASSWORD, NAO_QI_PORT, NAO_SSH_PORT, NAO_USERNAME


def _run_intro_via_ssh() -> None:
    import paramiko

    transport = paramiko.Transport((NAO_IP, NAO_SSH_PORT))
    transport.connect(username=NAO_USERNAME, password=NAO_PASSWORD)

    try:
        # Wake up the robot
        channel = transport.open_session()
        channel.exec_command("qicli call ALMotion.wakeUp")
        channel.recv_exit_status()
        channel.close()

        # Make the robot say the greeting
        channel = transport.open_session()
        greeting = "Buna! Sunt gata. Pune-mi o intrebare, te rog."
        channel.exec_command(f'qicli call ALTextToSpeech.say "{greeting}"')
        exit_status = channel.recv_exit_status()
        channel.close()

        if exit_status != 0:
            raise RuntimeError(f"qicli TTS command failed ({exit_status})")
    finally:
        transport.close()


def stand_up_and_greet() -> None:
    try:
        from naoqi import ALProxy

        motion = ALProxy("ALMotion", NAO_IP, NAO_QI_PORT)
        tts = ALProxy("ALTextToSpeech", NAO_IP, NAO_QI_PORT)

        motion.wakeUp()

        greeting = "Bună! Sunt gata. Pune-mi o întrebare, te rog."
        tts.say(greeting)
    except ImportError:
        try:
            print("[INFO] naoqi module unavailable, using SSH fallback for NAO startup greeting.")
            _run_intro_via_ssh()
        except Exception as exc:
            print(f"[WARN] NAO SSH startup greeting failed: {exc}")
    except Exception as exc:
        print(f"[WARN] NAO startup greeting failed: {exc}")
