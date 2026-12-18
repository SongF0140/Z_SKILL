"""Locate topic-specific Markdown and Qt pages locally without reading their contents."""
import argparse
from pathlib import Path

# Match exact stems. An unrelated note starting with the same chapter number must not match.
TOPICS = {
    "boot": "00-knowledge-map 00-hello-world 02-boot-nvs-spiffs 01-spiffs 01-led-blink 02-running-light 03-buzzer",
    "timing": "04-button-input 01-external-interrupt 03-gp-timer 04-esp-timer 05-pwm-servo "
              "05-multitask-intro 01-task-create-delete 02-task-suspend-resume",
    "capture": "01-adc-oneshot 02-adc-continuous 05-camera",
    "bus": "02-i2c 06-I2C 07-SPI 02-lcd-display 03-spi-lcd 04-spi-tf-sd-card",
    "wire": "01-uart 01-从双绞线到TCPIP通信 02-串口通信 03-RS232与RS485 04-Modbus-RTU 05-Modbus-TCP 08-CAN",
    "radio": "01-wifi-principle 01-wifi-sta 02-wifi-ap 03-ntp-time-sync 04-ble",
    "qt-io": "00-qt-knowledge-map 01-qt-first-program 03-cmake-build 04-cmake-qt6 05-vscode-cmake-template "
             "06-clion-project 08-object-tree 09-qstring-char 10-char-string 13-signal-slot 19-thread-movetothread",
    "qt-ui": "02-qt-widget-basic 07-rcc-resource 11-layout 12-random-timer 14-keypad 15-event-system "
             "16-mouse-event 17-keyboard-event 20-painter-base 21-speed-meter 22-sqlite",
}
PAGES = {
    "qt-io": "qtserialport/qserialport qtserialbus/qmodbusclient qtserialbus/qmodbuspdu qtcore/qthread qtcore/qiodevice",
    "qt-ui": "qtwidgets/qwidget qtgui/qpainter qtsql/qsqldatabase qtsql/qsqlquery",
}
FOLDERS = ("嵌入式笔记", "通信协议", "QT学习笔记")


def locate(root, relative_paths):
    root = root.resolve()
    for path in relative_paths:
        target = (root / path).resolve()
        if target.is_relative_to(root) and target.is_file():
            return target
    return None


def lookup(topic, notes=None, docs=None):
    if notes is not None:
        for stem in TOPICS[topic].split():
            paths = (Path(prefix) / folder / (stem + ".md")
                     for prefix in ("", "blog_knowledge") for folder in FOLDERS)
            yield stem, locate(notes, paths)
    if docs is not None:
        for page in PAGES[topic].split():
            yield page, locate(docs, [page + ".html"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("topic", choices=TOPICS)
    parser.add_argument("--notes", type=Path, help="笔记库或博客根目录")
    parser.add_argument("--qt-docs", type=Path, help="Qt 文档版本目录，仅适用于 qt-io 和 qt-ui")
    args = parser.parse_args()
    if not (args.notes or args.qt_docs):
        parser.error("需要 --notes 或 --qt-docs")
    if args.qt_docs and args.topic not in PAGES:
        parser.error("--qt-docs 仅适用于 qt-io 和 qt-ui")
    missing = False
    for name, match in lookup(args.topic, args.notes, args.qt_docs):
        print(match or f"未找到 {name}")
        missing |= match is None
    return int(missing)


if __name__ == "__main__":
    raise SystemExit(main())
