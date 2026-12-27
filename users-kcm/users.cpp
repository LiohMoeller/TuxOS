// SPDX-License-Identifier: GPL-2.0-or-later
#include <KQuickConfigModule>
#include <KPluginFactory>
#include <QFutureWatcher>
#include <QtConcurrentRun>
#include <QDir>
#include <QDirIterator>
#include <QFile>
#include <QFileInfo>
#include <QImageReader>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QProcess>
#include <QRegularExpression>
#include <QSet>
#include <QStandardPaths>
#include <QTemporaryFile>
#include <QUrl>
#include <QVariantList>
#include <systemd/sd-bus.h>
#include <systemd/sd-id128.h>
#include <crypt.h>
#include <sys/random.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <cerrno>
#include <limits>
#include "home_capacity.h"
#include <unistd.h>
#include <grp.h>
#include <cstring>
#include <memory>
#include <functional>
#include <algorithm>
#include <vector>
#include <QImage>
#include <QDebug>

namespace {
constexpr auto service = "org.freedesktop.home1";
constexpr auto path = "/org/freedesktop/home1";
constexpr auto iface = "org.freedesktop.home1.Manager";
using Bus = std::unique_ptr<sd_bus, decltype(&sd_bus_flush_close_unref)>;
using Message = std::unique_ptr<sd_bus_message, decltype(&sd_bus_message_unref)>;
struct Result { QString error; QVariantList users; QString storageMode; };
QString json(const QJsonObject &obj) { return QString::fromUtf8(QJsonDocument(obj).toJson(QJsonDocument::Compact)); }
// A home1 D-Bus "secret" argument is the inner object: upstream
// bus_message_read_secret() wraps it under "secret" itself. A full identity
// record (CreateHome or homectl --identity) needs the outer key explicitly.
QJsonObject passwordSecret(const QString &password) {
    return {{QStringLiteral("password"), QJsonArray{password}}};
}
QJsonObject identitySecret(const QString &password) {
    return {{QStringLiteral("secret"), passwordSecret(password)}};
}
bool validName(const QString &name) {
    return QRegularExpression(QStringLiteral("^[a-z][a-z0-9_-]{0,30}$")).match(name).hasMatch() &&
           name != QStringLiteral("root") && name != QStringLiteral("live");
}
bool validPassword(const QString &p) {
    return p.size() >= 8 && p.toUtf8().size() <= 255 && !p.contains(QChar::Null) &&
           !p.contains(QLatin1Char('\n')) && !p.contains(QLatin1Char('\r'));
}
Bus bus() {
    sd_bus *raw=nullptr;
    if (sd_bus_open_system(&raw) < 0) raw=nullptr;
    return Bus(raw, sd_bus_flush_close_unref);
}
Message request(sd_bus *b, const char *method, bool interactive) {
    sd_bus_message *raw=nullptr;
    if (b && sd_bus_message_new_method_call(b,&raw,service,path,iface,method)>=0) {
        if (sd_bus_message_sensitive(raw)<0 ||
            sd_bus_message_set_allow_interactive_authorization(raw,interactive)<0) {
            sd_bus_message_unref(raw);
            raw=nullptr;
        }
    }
    return Message(raw,sd_bus_message_unref);
}
QString call(sd_bus *b, sd_bus_message *m, sd_bus_message **reply=nullptr) {
    if (!m) return QStringLiteral("connection");
    sd_bus_error error=SD_BUS_ERROR_NULL;
    int r=sd_bus_call(b,m,180ULL*1000000,&error,reply);
    // Never display raw daemon text: it may contain account record data.
    QString name=QString::fromUtf8(error.name ? error.name : "");
    sd_bus_error_free(&error);
    if (r>=0) return {};
    // Only the validated D-Bus error name and errno, never a raw daemon
    // message or account record, are safe to use in diagnostics.
    if (QRegularExpression(QStringLiteral("^[A-Za-z0-9_.]{1,160}$")).match(name).hasMatch())
        qWarning().noquote() << "TuxOS home1" << sd_bus_message_get_member(m) << "failed:" << name << "errno" << -r;
    else
        qWarning() << "TuxOS home1 call failed; errno" << -r;
    if (r==-ENOSPC || name.contains(QStringLiteral("NoDiskSpace")) || name.contains(QStringLiteral("NoSpace"))) return QStringLiteral("space");
    if (name.contains(QStringLiteral("LowPasswordQuality"))) return QStringLiteral("quality");
    if (name.contains(QStringLiteral("BadPassword"))) return QStringLiteral("password");
    if (name.contains(QStringLiteral("AccessDenied")) || name.contains(QStringLiteral("InteractiveAuthorizationRequired")))
        return QStringLiteral("denied");
    return QStringLiteral("operation");
}
QString hashPassword(const QString &password) {
    unsigned char random[32];
    if (getrandom(random,sizeof random,0)!=sizeof random) return {};
    char salt[CRYPT_GENSALT_OUTPUT_SIZE]{};
    if (!crypt_gensalt_rn("$y$",0,reinterpret_cast<char*>(random),sizeof random,salt,sizeof salt)) return {};
    crypt_data data{};
    QByteArray bytes=password.toUtf8();
    const char *hashed=crypt_r(bytes.constData(),salt,&data);
    QString result=hashed && hashed[0]!='*' ? QString::fromUtf8(hashed) : QString();
    explicit_bzero(bytes.data(),bytes.size());
    explicit_bzero(&data,sizeof data);
    return result;
}
bool admin(const QString &name, uint gid) {
    const auto user=name.toUtf8();
    int count=0;
    getgrouplist(user.constData(),gid,nullptr,&count);
    if (count<=0 || count>4096) return false;
    std::vector<gid_t> groups(count);
    if (getgrouplist(user.constData(),gid,groups.data(),&count)<0) return false;
    struct group g{}, *out=nullptr;
    char buffer[16384];
    if (getgrnam_r("sudo",&g,buffer,sizeof buffer,&out)!=0 || !out) return false;
    return std::find(groups.begin(),groups.end(),g.gr_gid)!=groups.end();
}
Result list() {
    auto b=bus(); auto m=request(b.get(),"ListHomes",false);
    sd_bus_message *raw=nullptr;
    auto error=call(b.get(),m.get(),&raw);
    Message reply(raw,sd_bus_message_unref);
    if (!error.isEmpty()) return {error,{}};
    QVariantList users;
    if (sd_bus_message_enter_container(raw,'a',"(susussso)")<0) return {QStringLiteral("operation"),{}};
    const char *name,*state,*real,*home,*shell,*object;
    uint32_t uid,gid;
    int r;
    while ((r=sd_bus_message_read(raw,"(susussso)",&name,&uid,&state,&gid,&real,&home,&shell,&object))>0) {
        const auto user=QString::fromUtf8(name);
        if (!validName(user)) continue;
        const auto avatar=QStringLiteral("/var/cache/systemd/home/")+user+QStringLiteral("/avatar");
        users.append(QVariantMap{{QStringLiteral("name"),user},{QStringLiteral("realName"),QString::fromUtf8(real)},
            {QStringLiteral("own"),uid==getuid()},{QStringLiteral("administrator"),admin(user,gid)},
            {QStringLiteral("inactive"),QString::fromUtf8(state)==QStringLiteral("inactive")},
            {QStringLiteral("avatar"),QFileInfo::exists(avatar)?QUrl::fromLocalFile(avatar):QUrl()}});
    }
    return r<0 ? Result{QStringLiteral("operation"),{}} : Result{{},users};
}
// Use the local machine binding, which describes actual storage, not a
// desired fileSystemType in the portable record. Unknown/unregistered or
// mixed adaptive/legacy storage must not be guessed or overcommitted.
QString homeStorageMode(const QVariantList &users) {
    if (users.isEmpty()) return QStringLiteral("blocked");
    sd_id128_t machine;
    if (sd_id128_get_machine(&machine)<0) return QStringLiteral("blocked");
    char machineText[SD_ID128_STRING_MAX]{};
    sd_id128_to_string(machine,machineText);
    const auto machineId=QString::fromLatin1(machineText);
    struct stat home{};
    if (access("/home",R_OK|X_OK)<0 || stat("/home",&home)<0) return QStringLiteral("blocked");
    QSet<QString> images;
    for (const auto &image:QDir(QStringLiteral("/home")).entryInfoList(
             {QStringLiteral("*.home")},QDir::AllEntries|QDir::Hidden|QDir::System|QDir::NoDotAndDotDot)) {
        struct stat st{};
        if (lstat(QFile::encodeName(image.absoluteFilePath()).constData(),&st)<0 ||
            !S_ISREG(st.st_mode) || st.st_dev!=home.st_dev) return QStringLiteral("blocked");
        images.insert(image.absoluteFilePath());
    }
    bool dynamic=false, legacy=false;
    auto b=bus();
    for (const auto &entry:users) {
        const auto name=entry.toMap().value(QStringLiteral("name")).toString();
        if (!validName(name)) return QStringLiteral("blocked");
        const auto image=QStringLiteral("/home/")+name+QStringLiteral(".home");
        if (!images.remove(image)) return QStringLiteral("blocked");
        auto m=request(b.get(),"GetUserRecordByName",false);
        if (!m || sd_bus_message_append(m.get(),"s",name.toUtf8().constData())<0) return QStringLiteral("blocked");
        sd_bus_message *raw=nullptr; const auto error=call(b.get(),m.get(),&raw);
        Message reply(raw,sd_bus_message_unref);
        if (!error.isEmpty() || !raw) return QStringLiteral("blocked");
        const char *data,*object; int incomplete;
        // Homed filters privileged fields for other users; only public
        // regular and local-binding fields are consumed here, never logged.
        if (sd_bus_message_read(raw,"sbo",&data,&incomplete,&object)<0 || !data) return QStringLiteral("blocked");
        const auto document=QJsonDocument::fromJson(QByteArray(data));
        if (!document.isObject()) return QStringLiteral("blocked");
        const auto record=document.object();
        if (record.value(QStringLiteral("userName")).toString()!=name ||
            (!record.value(QStringLiteral("perMachine")).isUndefined() &&
             !record.value(QStringLiteral("perMachine")).isNull() &&
             (!record.value(QStringLiteral("perMachine")).isArray() ||
              !record.value(QStringLiteral("perMachine")).toArray().isEmpty()))) return QStringLiteral("blocked");
        const auto binding=record.value(QStringLiteral("binding")).toObject().value(machineId).toObject();
        if (binding.value(QStringLiteral("storage")).toString()!=QStringLiteral("luks") ||
            binding.value(QStringLiteral("imagePath")).toString()!=image) return QStringLiteral("blocked");
        const auto fs=binding.value(QStringLiteral("fileSystemType")).toString();
        if (fs==QStringLiteral("ext4")) { legacy=true; continue; }
        if (fs!=QStringLiteral("btrfs")) return QStringLiteral("blocked");
        const auto resize=record.value(QStringLiteral("autoResizeMode"));
        const auto weight=record.value(QStringLiteral("rebalanceWeight"));
        const auto discard=record.value(QStringLiteral("luksDiscard"));
        const auto offline=record.value(QStringLiteral("luksOfflineDiscard"));
        if (resize.toString()==QStringLiteral("shrink-and-grow") && weight.toInt(-1)==100 &&
            discard.isBool() && !discard.toBool() && offline.isBool() && offline.toBool()) dynamic=true;
        else if (resize.toString()==QStringLiteral("off") && weight.toInt(-1)==0 &&
                 discard.isBool() && !discard.toBool() && offline.isBool() && !offline.toBool()) legacy=true;
        else return QStringLiteral("blocked");
    }
    if (!images.isEmpty() || (dynamic && legacy)) return QStringLiteral("blocked");
    return dynamic ? QStringLiteral("dynamic") : legacy ? QStringLiteral("legacy") : QStringLiteral("blocked");
}
Result listWithPolicy() {
    auto result=list();
    result.storageMode=result.error.isEmpty() ? homeStorageMode(result.users) : QStringLiteral("blocked");
    return result;
}
// Read filesystem and inode allocation metadata only; never open another
// user's encrypted image or identity. Home files live on the root-owned
// /home filesystem. An inactive sparse image still needs all its logical
// bytes reallocated on login with the standard homed discard policy.
qint64 homeCapacity() {
    struct stat home{};
    struct statvfs fs{};
    if (access("/home",R_OK|X_OK)<0 || stat("/home",&home)<0 || statvfs("/home",&fs)<0 || !fs.f_frsize)
        return 0;
    const auto max=std::numeric_limits<std::uint64_t>::max();
    if (fs.f_blocks>max/fs.f_frsize || fs.f_bavail>max/fs.f_frsize)
        return 0;
    std::uint64_t available=fs.f_bavail*fs.f_frsize, outstanding=0;
    const auto images=QDir(QStringLiteral("/home")).entryInfoList(
        {QStringLiteral("*.home")}, QDir::Files|QDir::Hidden|QDir::System|QDir::NoSymLinks);
    for (const auto &image:images) {
        struct stat st{};
        if (lstat(QFile::encodeName(image.absoluteFilePath()).constData(),&st)<0)
            return 0;
        if (!S_ISREG(st.st_mode) || st.st_dev!=home.st_dev)
            continue;
        if (st.st_size<0 || st.st_blocks<0 || std::uint64_t(st.st_blocks)>max/512)
            return 0;
        const auto logical=std::uint64_t(st.st_size), allocated=std::uint64_t(st.st_blocks)*512;
        if (logical>allocated) {
            const auto hole=logical-allocated;
            if (hole>available || outstanding>available-hole)
                return 0;
            outstanding+=hole;
        }
    }
    const auto capacity=TuxOS::newHomeCapacity(fs.f_blocks*fs.f_frsize,available,outstanding);
    return capacity>std::uint64_t(std::numeric_limits<qint64>::max()) ? 0 : qint64(capacity);
}
QString create(const QString &name,const QString &real,const QString &password,bool administrator) {
    if (!validName(name) || !validPassword(password) || real.trimmed().isEmpty() || real.size()>80) return QStringLiteral("invalid");
    const auto homes=list();
    if (!homes.error.isEmpty()) return homes.error;
    const auto mode=homeStorageMode(homes.users);
    if (mode==QStringLiteral("blocked")) return QStringLiteral("mixedStorage");
    const bool legacy=mode==QStringLiteral("legacy");
    const auto capacity=legacy ? homeCapacity() : qint64(2)*1024*1024*1024;
    if (!capacity) return QStringLiteral("space");
    auto hash=hashPassword(password);
    if (hash.isEmpty()) return QStringLiteral("operation");
    QJsonObject record=identitySecret(password);
    record.insert(QStringLiteral("userName"),name);
    record.insert(QStringLiteral("realName"),real.trimmed());
    record.insert(QStringLiteral("storage"),QStringLiteral("luks"));
    // Fresh machines start modestly, then homed redistributes actual free
    // space. Legacy-only machines must reserve old sparse commitments in
    // a fully allocated fixed NEW Btrfs home; old records never change.
    record.insert(QStringLiteral("fileSystemType"),QStringLiteral("btrfs"));
    record.insert(QStringLiteral("diskSize"),QJsonValue(capacity));
    record.insert(QStringLiteral("autoResizeMode"),legacy ? QStringLiteral("off") : QStringLiteral("shrink-and-grow"));
    record.insert(QStringLiteral("rebalanceWeight"),legacy ? 0 : 100);
    record.insert(QStringLiteral("luksDiscard"),false);
    record.insert(QStringLiteral("luksOfflineDiscard"),!legacy);
    record.insert(QStringLiteral("disposition"),QStringLiteral("regular"));
    record.insert(QStringLiteral("enforcePasswordPolicy"),true);
    record.insert(QStringLiteral("privileged"),QJsonObject{{QStringLiteral("hashedPassword"),QJsonArray{hash}}});
    if (administrator) record.insert(QStringLiteral("memberOf"),QJsonArray{QStringLiteral("sudo")});
    auto b=bus(); auto m=request(b.get(),"CreateHome",true);
    QByteArray data=json(record).toUtf8();
    int r=m?sd_bus_message_append(m.get(),"s",data.constData()):-1;
    explicit_bzero(data.data(),data.size());
    return r<0 ? QStringLiteral("connection"):call(b.get(),m.get());
}
QString changePassword(const QString &name,const QString &old,const QString &next) {
    if (!validName(name) || old.isEmpty() || !validPassword(next)) return QStringLiteral("invalid");
    auto b=bus(); auto m=request(b.get(),"ChangePasswordHome",true);
    auto a=json(passwordSecret(next)).toUtf8(), c=json(passwordSecret(old)).toUtf8();
    int r=m?sd_bus_message_append(m.get(),"sss",name.toUtf8().constData(),a.constData(),c.constData()):-1;
    explicit_bzero(a.data(),a.size()); explicit_bzero(c.data(),c.size());
    return r<0 ? QStringLiteral("connection"):call(b.get(),m.get());
}
QString remove(const QString &name) {
    if (!validName(name)) return QStringLiteral("invalid");
    const auto homes=list();
    if (!homes.error.isEmpty()) return homes.error;
    bool permitted=false, targetAdmin=false, currentAdmin=false;
    int administrators=0;
    for (auto entry:homes.users) {
        const auto u=entry.toMap();
        if (u.value(QStringLiteral("administrator")).toBool()) {
            ++administrators;
            if (u.value(QStringLiteral("own")).toBool()) currentAdmin=true;
        }
        if (u.value(QStringLiteral("name")).toString()==name) {
            targetAdmin=u.value(QStringLiteral("administrator")).toBool();
            permitted=!u.value(QStringLiteral("own")).toBool() && u.value(QStringLiteral("inactive")).toBool();
        }
    }
    if (!currentAdmin || (targetAdmin && administrators<=1)) return QStringLiteral("denied");
    if (!permitted) return QStringLiteral("active");
    auto b=bus(); auto m=request(b.get(),"RemoveHome",true);
    return !m || sd_bus_message_append(m.get(),"s",name.toUtf8().constData())<0 ?
        QStringLiteral("connection"):call(b.get(),m.get());
}
QString setAvatar(const QString &name,const QUrl &url,const QString &password) {
    if (!validName(name)||!url.isLocalFile()||password.isEmpty()) return QStringLiteral("invalid");
    const auto homes=list();
    if (!homes.error.isEmpty()) return homes.error;
    bool own=false;
    for (auto e:homes.users) {auto u=e.toMap(); if (u.value(QStringLiteral("name")).toString()==name) own=u.value(QStringLiteral("own")).toBool();}
    if (!own) return QStringLiteral("denied");
    QImageReader reader(url.toLocalFile());
    const auto size=reader.size();
    if (!size.isValid() || size.width()>8192 || size.height()>8192 || QFileInfo(url.toLocalFile()).size()>32*1024*1024)
        return QStringLiteral("image");
    reader.setAutoTransform(true);
    reader.setScaledSize(size.scaled(256,256,Qt::KeepAspectRatio));
    auto image=reader.read();
    if (image.isNull()) return QStringLiteral("image");
    QTemporaryFile png(QDir::tempPath()+QStringLiteral("/tuxos-avatar-XXXXXX"));
    if (!png.open() || !image.save(&png,"PNG") || !png.flush()) return QStringLiteral("image");
    // homectl owns merging the blob directory, signing and synchronizing the
    // underlying home. Supply the password only on a private stdin pipe.
    auto b=bus(); auto m=request(b.get(),"GetUserRecordByName",false);
    if (!m || sd_bus_message_append(m.get(),"s",name.toUtf8().constData())<0) return QStringLiteral("connection");
    sd_bus_message *raw=nullptr; auto error=call(b.get(),m.get(),&raw);
    Message reply(raw,sd_bus_message_unref);
    if (!error.isEmpty()) return error;
    const char *data,*object; int incomplete;
    if (sd_bus_message_read(raw,"sbo",&data,&incomplete,&object)<0 || incomplete) return QStringLiteral("denied");
    auto doc=QJsonDocument::fromJson(QByteArray(data));
    if (!doc.isObject()) return QStringLiteral("operation");
    auto record=doc.object();
    if (record.value(QStringLiteral("userName")).toString()!=name) return QStringLiteral("denied");
    for (auto key:{"binding","status","signature","blobManifest","lastChangeUSec","secret"})
        record.remove(QString::fromLatin1(key));
    record.insert(QStringLiteral("secret"),passwordSecret(password));
    QProcess proc;
    // No password on the command line, environment, or in a temporary file.
    proc.setStandardOutputFile(QProcess::nullDevice());
    proc.setStandardErrorFile(QProcess::nullDevice());
    proc.start(QStringLiteral("/usr/bin/homectl"),{QStringLiteral("--identity=-"),QStringLiteral("--avatar=")+png.fileName(),QStringLiteral("update"),name});
    if (!proc.waitForStarted(5000)) return QStringLiteral("operation");
    QByteArray input=json(record).toUtf8();
    proc.write(input); proc.closeWriteChannel();
    explicit_bzero(input.data(),input.size());
    if (!proc.waitForFinished(180000)) {proc.kill();proc.waitForFinished();return QStringLiteral("operation");}
    if (proc.exitStatus()!=QProcess::NormalExit || proc.exitCode()!=0) return QStringLiteral("operation");
    // The portable homed blob remains the source of truth. Plasma Login
    // Manager may use AccountsService's public avatar cache instead.
    const auto avatarPath=QStringLiteral("/var/cache/systemd/home/")+name+QStringLiteral("/avatar");
    if (!QFileInfo::exists(avatarPath)) return QStringLiteral("avatarSync");
    sd_bus_message *findRaw=nullptr;
    if (sd_bus_message_new_method_call(b.get(),&findRaw,"org.freedesktop.Accounts","/org/freedesktop/Accounts",
                                       "org.freedesktop.Accounts","FindUserByName")<0)
        return QStringLiteral("avatarSync");
    Message find(findRaw,sd_bus_message_unref);
    if (sd_bus_message_append(find.get(),"s",name.toUtf8().constData())<0) return QStringLiteral("avatarSync");
    sd_bus_message *userRaw=nullptr;
    if (!call(b.get(),find.get(),&userRaw).isEmpty()) return QStringLiteral("avatarSync");
    Message user(userRaw,sd_bus_message_unref);
    const char *userPath=nullptr;
    if (sd_bus_message_read(user.get(),"o",&userPath)<0) return QStringLiteral("avatarSync");
    sd_bus_message *setRaw=nullptr;
    if (sd_bus_message_new_method_call(b.get(),&setRaw,"org.freedesktop.Accounts",userPath,
                                       "org.freedesktop.Accounts.User","SetIconFile")<0)
        return QStringLiteral("avatarSync");
    Message set(setRaw,sd_bus_message_unref);
    if (sd_bus_message_set_allow_interactive_authorization(set.get(),true)<0 ||
        sd_bus_message_append(set.get(),"s",avatarPath.toUtf8().constData())<0 ||
        !call(b.get(),set.get()).isEmpty()) return QStringLiteral("avatarSync");
    return {};
}
}

class Users : public KQuickConfigModule {
    Q_OBJECT
    Q_PROPERTY(QVariantList users READ users NOTIFY changed)
    Q_PROPERTY(bool busy READ busy NOTIFY changed)
    Q_PROPERTY(QString error READ error NOTIFY changed)
    Q_PROPERTY(QString storageMode READ storageMode NOTIFY changed)
    Q_PROPERTY(QVariantList avatars READ avatars CONSTANT)
public:
    Users(QObject *parent,const KPluginMetaData &data):KQuickConfigModule(parent,data) {
        setButtons({});
        connect(&watcher,&QFutureWatcher<Result>::finished,this,[this] {
            auto result=watcher.result(); m_error=result.error; if(m_error.isEmpty()||m_error==QStringLiteral("avatarSync")){m_users=result.users; m_storageMode=result.storageMode;}
            m_busy=false; Q_EMIT changed();
        });
        refresh();
    }
    QVariantList users() const {return m_users;}
    bool busy() const {return m_busy;}
    QString error() const {return m_error;}
    QString storageMode() const {return m_storageMode;}
    QVariantList avatars() const {
        QVariantList result;
        for (auto dir : {QStringLiteral("/usr/share/plasma/avatars"),QStringLiteral("/usr/share/pixmaps/faces"),QStringLiteral("/usr/share/sddm/faces")}) {
            QDirIterator it(dir,{QStringLiteral("*.png"),QStringLiteral("*.jpg"),QStringLiteral("*.jpeg"),QStringLiteral("*.webp")},
                           QDir::Files|QDir::Readable,QDirIterator::Subdirectories);
            while (it.hasNext()) result.append(QUrl::fromLocalFile(it.next()));
        }
        return result;
    }
    Q_INVOKABLE void refresh() { start([] {return listWithPolicy();}); }
    Q_INVOKABLE void add(const QString &n,const QString &r,const QString &p,bool a) { change([=]{return create(n,r,p,a);}); }
    Q_INVOKABLE void password(const QString &n,const QString &old,const QString &p) { change([=]{return changePassword(n,old,p);}); }
    Q_INVOKABLE void erase(const QString &n) {change([=]{return remove(n);});}
    Q_INVOKABLE void avatar(const QString &n,const QUrl &url,const QString &password) {change([=]{return setAvatar(n,url,password);});}
Q_SIGNALS:
    void changed();
private:
    void start(std::function<Result()> fn) {
        if(m_busy)return;
        m_busy=true; m_error.clear(); Q_EMIT changed();
        watcher.setFuture(QtConcurrent::run(std::move(fn)));
    }
    void change(std::function<QString()> fn) {
        start([fn=std::move(fn)] {
            auto error=fn();
            if (error.isEmpty()) return listWithPolicy();
            if (error==QStringLiteral("avatarSync")) { auto result=listWithPolicy(); if(result.error.isEmpty())result.error=error; return result; }
            return Result{error,{}};
        });
    }
    QFutureWatcher<Result> watcher;
    QVariantList m_users;
    bool m_busy=false;
    QString m_error;
    QString m_storageMode=QStringLiteral("blocked");
};
K_PLUGIN_CLASS_WITH_JSON(Users,"kcm_tuxos_users.json")
#include "users.moc"
