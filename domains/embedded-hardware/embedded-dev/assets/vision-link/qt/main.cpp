#include <QCoreApplication>
#include <cstdio>
#include <QProcess>
#include <QFileInfo>

int main(int argc, char *argv[]) {
    QCoreApplication app(argc, argv);
    if (argc != 2) return 2;
    QProcess link;
    link.start(QFileInfo(app.arguments().at(1)).absoluteFilePath(), QStringList{});
    if (!link.waitForStarted(3000)) return 3;
    // Same packets as bridge.py. The middle packet has a bad CRC.
    const auto data = QByteArray::fromHex("a55a2a035a04 a55a2a035a05 a55a2b033f53");
    for (const char b : data)
        link.write("1 " + QByteArray::number(static_cast<unsigned char>(b), 16) + "\n");
    link.closeWriteChannel();
    if (!link.waitForFinished(5000) || link.exitStatus()!=QProcess::NormalExit || link.exitCode())
        return 4;
    const auto reply = link.readAllStandardOutput().replace("\r\n","\n");
    std::fwrite(reply.constData(), 1, static_cast<size_t>(reply.size()), stdout);
    return reply=="ACK 42 1\nACK 43 0\n" ? 0 : 1;
}
