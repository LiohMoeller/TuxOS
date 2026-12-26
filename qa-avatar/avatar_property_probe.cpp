// SPDX-License-Identifier: GPL-2.0-or-later
// Native isolated QA of a potential Plasma Login Manager fallback. This is
// deliberately not a production library, login helper, or authentication path.
#include <KUser>
#include <QCoreApplication>
#include <QDBusConnection>
#include <QDBusMessage>
#include <QDBusObjectPath>
#include <QDBusReply>
#include <QFile>
#include <QFileInfo>
#include <QImage>
#include <QTemporaryDir>
#include <QVariantMap>
#include <cstdlib>
#include <unistd.h>

static constexpr auto service = "org.freedesktop.Accounts";
static constexpr auto userInterface = "org.freedesktop.Accounts.User";

static void require(bool ok, const char *message)
{
    if (!ok) {
        qCritical("%s", message);
        std::exit(1);
    }
}

static QString checkedIconPath(const QVariantMap &properties, qulonglong uid, const QString &name)
{
    // Do not infer a homed user's identity from a filename or UID range.
    // Match AccountsService's actual identity against the current NSS user.
    bool uidValid = false;
    const auto accountUid = properties.value(QStringLiteral("Uid")).toULongLong(&uidValid);
    if (!uidValid || accountUid != uid || properties.value(QStringLiteral("UserName")).toString() != name || name.isEmpty()) {
        return {};
    }
    const QFileInfo icon(properties.value(QStringLiteral("IconFile")).toString());
    if (icon.isAbsolute() && icon.isFile() && !icon.isSymLink() && icon.isReadable()) {
        return icon.absoluteFilePath();
    }
    return {};
}

static QString accountsServiceIcon(const KUser &user)
{
    if (!user.isValid()) {
        return {};
    }
    const auto uid = static_cast<qulonglong>(user.userId().nativeId());
    const auto bus = QDBusConnection::systemBus();
    auto find = QDBusMessage::createMethodCall(QString::fromLatin1(service), QStringLiteral("/org/freedesktop/Accounts"),
                                              QString::fromLatin1(service), QStringLiteral("FindUserById"));
    find << QVariant::fromValue(static_cast<qlonglong>(uid));
    const QDBusReply<QDBusObjectPath> object(bus.call(find, QDBus::Block, 750));
    if (!object.isValid() || object.value().path().isEmpty()) {
        return {};
    }
    auto get = QDBusMessage::createMethodCall(QString::fromLatin1(service), object.value().path(),
                                             QStringLiteral("org.freedesktop.DBus.Properties"), QStringLiteral("GetAll"));
    get << QString::fromLatin1(userInterface);
    const QDBusReply<QVariantMap> props(bus.call(get, QDBus::Block, 750));
    if (!props.isValid()) {
        return {};
    }
    return checkedIconPath(props.value(), uid, user.loginName());
}

static void testInput()
{
    QTemporaryDir dir;
    require(dir.isValid(), "no temporary directory");
    const auto icon = dir.filePath(QStringLiteral("avatar.png"));
    QImage img(16, 16, QImage::Format_ARGB32);
    img.fill(Qt::green);
    require(img.save(icon), "cannot save disposable icon");
    const auto link = dir.filePath(QStringLiteral("avatar-link"));
    require(QFile::link(icon, link), "cannot create disposable symlink");
    QVariantMap properties{
        {QStringLiteral("Uid"), QVariant::fromValue(60001ULL)},
        {QStringLiteral("UserName"), QStringLiteral("avatarqa")},
        {QStringLiteral("IconFile"), icon},
    };
    require(checkedIconPath(properties, 60001, QStringLiteral("avatarqa")) == icon, "matching account rejected");
    require(checkedIconPath(properties, 60002, QStringLiteral("avatarqa")).isEmpty(), "UID collision accepted");
    require(checkedIconPath(properties, 60001, QStringLiteral("other")).isEmpty(), "username collision accepted");
    properties[QStringLiteral("IconFile")] = link;
    require(checkedIconPath(properties, 60001, QStringLiteral("avatarqa")).isEmpty(), "symbolic link accepted");
    properties[QStringLiteral("IconFile")] = QStringLiteral("relative.png");
    require(checkedIconPath(properties, 60001, QStringLiteral("avatarqa")).isEmpty(), "relative path accepted");
    properties[QStringLiteral("IconFile")] = dir.filePath(QStringLiteral("missing"));
    require(checkedIconPath(properties, 60001, QStringLiteral("avatarqa")).isEmpty(), "missing path accepted");
    properties[QStringLiteral("IconFile")] = dir.path();
    require(checkedIconPath(properties, 60001, QStringLiteral("avatarqa")).isEmpty(), "directory accepted");
    qInfo("QA_AVATAR_NATIVE_INPUT_VALIDATION");
}

int main(int argc, char **argv)
{
    QCoreApplication app(argc, argv);
    const auto args = app.arguments();
    if (args.size() == 2 && args.at(1) == QStringLiteral("--unit")) {
        testInput();
        return 0;
    }
    require(args.size() == 4, "expected disposable account, icon path and other account");
    const KUser caller(KUser::UseRealUserID);
    require(getuid() != 0 && caller.loginName() == QStringLiteral("plasmalogin"), "probe must run as original greeter uid");
    const KUser target(args.at(1)), other(args.at(3));
    const QString expected(args.at(2));
    require(target.isValid() && other.isValid(), "NSS accounts unavailable");
    require(target.userId().nativeId() != other.userId().nativeId(), "duplicate NSS uid");
    const auto current = target.faceIconPath();
    qInfo("QA_AVATAR_ORIGINAL_KUSER_MATCH=%s", current == expected ? "yes" : "no");
    const auto path = accountsServiceIcon(target);
    require(path == expected, "AccountsService's matching IconFile is not the public homed avatar");
    require(!QImage(path).isNull(), "public icon is not decodable by greeter");
    // No avatar lookup for another account may resolve to target's blob.
    require(accountsServiceIcon(other) != expected, "different account resolved to target avatar");
    qInfo("QA_AVATAR_NATIVE_ACCOUNTS_SERVICE_GREETER");
    return 0;
}
