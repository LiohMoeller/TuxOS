#include <QCoreApplication>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QTextStream>
#include <QByteArray>

#include <backend/corebackend.h>
#include <backend/corebackendmanager.h>
#include <core/device.h>
#include <core/diskdevice.h>
#include <core/partition.h>
#include <core/partitiontable.h>

#include <memory>

static QJsonArray partitionList(const PartitionNode *node)
{
    QJsonArray result;
    if (!node) return result;

    for (Partition *part : node->children()) {
        QJsonObject item;
        item.insert(QStringLiteral("path"), part->partitionPath());
        item.insert(QStringLiteral("label"), part->label());
        item.insert(QStringLiteral("type"), part->type());
        item.insert(QStringLiteral("uuid"), part->uuid());
        item.insert(QStringLiteral("size_bytes"), static_cast<double>(part->capacity()));
        item.insert(QStringLiteral("mounted"), part->isMounted());
        item.insert(QStringLiteral("mountpoint"), part->mountPoint());
        item.insert(QStringLiteral("unallocated"),
                    part->roles().has(PartitionRole::Unallocated));
        if (!part->isFileSystemNullptr()) {
            item.insert(QStringLiteral("filesystem"), FileSystem::untranslatedNameForType(part->fileSystem().type()));
            item.insert(QStringLiteral("filesystem_uuid"), part->fileSystem().uuid());
        } else {
            item.insert(QStringLiteral("filesystem"), QString());
            item.insert(QStringLiteral("filesystem_uuid"), QString());
        }
        item.insert(QStringLiteral("children"), partitionList(part));
        result.append(item);
    }
    return result;
}

int main(int argc, char **argv)
{
    QCoreApplication app(argc, argv);
    QJsonArray devices;

    const QByteArray requested = qgetenv("KPMCORE_BACKEND");
    const QString backendName = requested.isEmpty()
        ? CoreBackendManager::defaultBackendName()
        : QString::fromLocal8Bit(requested);

    auto *manager = CoreBackendManager::self();
    if (!manager->load(backendName) || !manager->backend()) {
        QTextStream(stderr) << "KPMcore backend unavailable\n";
        return 2;
    }

    // Scanning creates descriptive Device/Partition objects only. No operation
    // stack, partition operation, format, mount, or write API is invoked here.
    const QList<Device *> found = manager->backend()->scanDevices(ScanFlags());
    for (Device *device : found) {
        if (!device) continue;
        QJsonObject item;
        item.insert(QStringLiteral("path"), device->deviceNode());
        item.insert(QStringLiteral("name"), device->name());
        item.insert(QStringLiteral("pretty_name"), device->prettyName());
        item.insert(QStringLiteral("capacity_bytes"), static_cast<double>(device->capacity()));
        item.insert(QStringLiteral("logical_sector_size"),
                    static_cast<double>(device->logicalSize()));
        item.insert(QStringLiteral("total_logical_sectors"),
                    static_cast<double>(device->totalLogical()));
        item.insert(QStringLiteral("device_type"),
                    device->type() == Device::Type::Disk_Device
                        ? QStringLiteral("disk") : QStringLiteral("other"));

        const PartitionTable *table = device->partitionTable();
        item.insert(QStringLiteral("partition_table"),
                    table ? table->typeName() : QString());
        item.insert(QStringLiteral("partitions"), partitionList(table));
        devices.append(item);
    }

    qDeleteAll(found);
    manager->unload();

    QJsonObject output;
    output.insert(QStringLiteral("schema"), 1);
    output.insert(QStringLiteral("backend"), backendName);
    output.insert(QStringLiteral("devices"), devices);
    QTextStream(stdout) << QJsonDocument(output).toJson(QJsonDocument::Compact) << Qt::endl;
    return 0;
}
