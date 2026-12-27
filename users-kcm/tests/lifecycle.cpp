// SPDX-License-Identifier: GPL-2.0-or-later
// Built only for CI. Load the installed KCM, not a mock of home1 or polkit.
#include <KPluginFactory>
#include <KPluginMetaData>
#include <KQuickConfigModule>
#include <QGuiApplication>
#include <QElapsedTimer>
#include <QEventLoop>
#include <QMetaObject>
#include <QThread>
#include <QTextStream>
#include <QIODevice>
#include <QVariantList>
#include <QUrl>
#include <QImage>
#include <QColor>
#include <QTemporaryFile>
#include <unistd.h>
#include <cstdio>
#include <cstdlib>

static void require(bool condition, const char *stage) {
    if (!condition) {
        std::fprintf(stderr, "QA_FAIL_KCM_%s\n", stage);
        std::exit(1);
    }
}
static void waitFor(QObject *module, const char *stage, bool success = true) {
    QElapsedTimer timer;
    timer.start();
    while (module->property("busy").toBool() && timer.elapsed() < 190000) {
        QCoreApplication::processEvents(QEventLoop::AllEvents, 100);
        QThread::msleep(25);
    }
    require(!module->property("busy").toBool(), stage);
    const auto error = module->property("error").toString();
    if (!error.isEmpty()) {
        // The KCM exposes only bounded error codes, never daemon messages.
        std::fprintf(stderr, "KCM stage %s returned (%s)\n", stage, qPrintable(error));
    }
    require(error.isEmpty() == success, stage);
}
static QVariantMap account(QObject *module, const QString &name) {
    for (const auto &entry : module->property("users").toList()) {
        auto map = entry.toMap();
        if (map.value(QStringLiteral("name")).toString() == name)
            return map;
    }
    return {};
}
int main(int argc, char **argv) {
    QGuiApplication app(argc, argv);
    require(getuid() != 0, "NON_ROOT");
    auto result = KPluginFactory::instantiatePlugin<KQuickConfigModule>(
        KPluginMetaData(QStringLiteral("/usr/lib/x86_64-linux-gnu/qt6/plugins/plasma/kcms/systemsettings/kcm_tuxos_users.so")));
    QObject *module = result.plugin;
    require(module, "LOAD");
    waitFor(module, "LIST");
    const auto installed = account(module, QStringLiteral("astronaut"));
    require(installed.value(QStringLiteral("own")).toBool() &&
            installed.value(QStringLiteral("administrator")).toBool(), "ADMIN");
    const QString name = QStringLiteral("kcmtest");
    if (app.arguments().contains(QStringLiteral("--remove"))) {
        require(QMetaObject::invokeMethod(module, "erase", Q_ARG(QString, name)), "INVOKE_REMOVE");
        waitFor(module, "REMOVE");
        require(account(module, name).isEmpty(), "REMOVED");
        return 0;
    }
    QTextStream input(stdin, QIODevice::ReadOnly);
    const QString adminPassword = input.readLine();
    const QString oldPassword = input.readLine();
    const QString newPassword = input.readLine();
    require(!adminPassword.isEmpty() && oldPassword.size() >= 24 &&
            newPassword.size() >= 24 && oldPassword != newPassword, "INPUT");
    require(account(module, name).isEmpty(), "NEW_ACCOUNT");
    require(QMetaObject::invokeMethod(module, "add", Q_ARG(QString, name),
        Q_ARG(QString, QStringLiteral("Cosmonaut")), Q_ARG(QString, oldPassword),
        Q_ARG(bool, false)), "INVOKE_CREATE");
    waitFor(module, "CREATE");
    std::fprintf(stderr, "QA_KCM_CREATE_OK\n");
    auto created = account(module, name);
    require(!created.isEmpty() && created.value(QStringLiteral("realName")).toString() == QStringLiteral("Cosmonaut") &&
            !created.value(QStringLiteral("administrator")).toBool() &&
            !created.value(QStringLiteral("own")).toBool() &&
            created.value(QStringLiteral("inactive")).toBool(), "STANDARD_USER");
    require(QMetaObject::invokeMethod(module, "password", Q_ARG(QString, name),
        Q_ARG(QString, QStringLiteral("invalid-current-password")), Q_ARG(QString, newPassword)), "INVOKE_BAD_PASSWORD");
    waitFor(module, "BAD_PASSWORD", false);
    require(module->property("error").toString() == QStringLiteral("password"), "BAD_PASSWORD_REASON");
    std::fprintf(stderr, "QA_KCM_BAD_PASSWORD_REJECTED\n");
    require(QMetaObject::invokeMethod(module, "password", Q_ARG(QString, name),
        Q_ARG(QString, oldPassword), Q_ARG(QString, newPassword)), "INVOKE_PASSWORD");
    waitFor(module, "PASSWORD");
    std::fprintf(stderr, "QA_KCM_PASSWORD_OK\n");
    const auto avatars = module->property("avatars").toList();
    require(!avatars.isEmpty(), "PLASMA_AVATARS");
    QTemporaryFile visualAvatar;
    require(visualAvatar.open(), "VISUAL_AVATAR");
    QImage visual(256, 256, QImage::Format_RGB32);
    visual.fill(QColor(36, 230, 91));
    require(visual.save(&visualAvatar, "PNG") && visualAvatar.flush(), "VISUAL_AVATAR_IMAGE");
    require(QMetaObject::invokeMethod(module, "avatar", Q_ARG(QString, QStringLiteral("astronaut")),
        Q_ARG(QUrl, QUrl::fromLocalFile(visualAvatar.fileName())), Q_ARG(QString, adminPassword)), "INVOKE_AVATAR");
    waitFor(module, "AVATAR");
    require(!account(module, QStringLiteral("astronaut")).value(QStringLiteral("avatar")).toUrl().isEmpty(), "AVATAR_CACHE");
    return 0;
}
