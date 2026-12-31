// SPDX-License-Identifier: GPL-2.0-or-later
#include <KQuickConfigModule>
#include <KPluginFactory>
#include <QJsonDocument>
#include <QJsonObject>
#include <QProcess>
#include <QTimer>
#include <QVariantMap>

class HardwareDrivers : public KQuickConfigModule {
    Q_OBJECT
    Q_PROPERTY(bool busy READ busy NOTIFY changed)
    Q_PROPERTY(bool failed READ failed NOTIFY changed)
    Q_PROPERTY(QVariantMap inventory READ inventory NOTIFY changed)
public:
    HardwareDrivers(QObject *parent, const KPluginMetaData &data) : KQuickConfigModule(parent, data) {
        setButtons({});
        timer.setSingleShot(true);
        connect(&timer, &QTimer::timeout, this, [this] { process.kill(); });
        connect(&process, &QProcess::readyReadStandardError, this, [this] { process.readAllStandardError(); });
        connect(&process, &QProcess::errorOccurred, this, [this](QProcess::ProcessError error) {
            if (error == QProcess::FailedToStart) finish({});
        });
        connect(&process, &QProcess::finished, this, [this](int code, QProcess::ExitStatus status) {
            const auto doc = QJsonDocument::fromJson(process.readAllStandardOutput());
            if (code || status != QProcess::NormalExit || !doc.isObject()
                || doc.object().value(QStringLiteral("schema")).toInt() != 1) {
                finish({});
                return;
            }
            finish(doc.object().toVariantMap());
        });
    }
    bool busy() const { return m_busy; }
    bool failed() const { return m_failed; }
    QVariantMap inventory() const { return m_inventory; }
    Q_INVOKABLE void refresh() {
        if (m_busy) return;
        m_busy = true; m_failed = false; m_inventory.clear();
        Q_EMIT changed();
        process.start(QStringLiteral("/usr/bin/python3"), {QStringLiteral("-I"), QStringLiteral("/usr/lib/tuxos/hardwaredrivers.py")});
        timer.start(20000);
    }
    Q_INVOKABLE void openPrinters() {
        QProcess::startDetached(QStringLiteral("/usr/bin/systemsettings"), {QStringLiteral("kcm_printer_manager")});
    }
Q_SIGNALS:
    void changed();
private:
    void finish(const QVariantMap &value) {
        timer.stop(); m_inventory = value; m_failed = value.isEmpty(); m_busy = false;
        Q_EMIT changed();
    }
    QProcess process;
    QTimer timer;
    QVariantMap m_inventory;
    bool m_busy = false;
    bool m_failed = false;
};
K_PLUGIN_CLASS_WITH_JSON(HardwareDrivers,"kcm_tuxos_hardwaredrivers.json")
#include "hardware.moc"
