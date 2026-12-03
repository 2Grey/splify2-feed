# splify2-feed

Неофициальный фид пакетов `splify2` и `steer-core` для OpenWrt 24.10 и 25.12.

## Как обновляется фид

GitHub Actions запускает сборку каждые шесть часов. Ручной запуск доступен через
**Actions → Build splify2 feeds → Run workflow**. [Запуски workflow](https://github.com/2Grey/splify2-feed/actions/workflows/feed.yml)

1. Workflow читает `version.json` из репозитория `splify2/releases` и выбирает стабильные
   версии панели `splify2` и ядра `steer-core`. [Манифест релизов](https://github.com/splify2/releases/blob/main/version.json)
2. Загрузчик скачивает готовые `.ipk` и `.apk` из Releases этого репозитория и сверяет
   размер и SHA-256 каждого файла с манифестом. При сбое скачивания пробует запасные ссылки
   из того же манифеста. [Релизы splify2](https://github.com/splify2/releases/releases)
3. Workflow собирает фид для каждой архитектуры, для которой выпущен `steer-core`.
   Для OpenWrt 24.10 он формирует `Packages.gz` и подпись `Packages.sig`, для OpenWrt
   25.12 — подписанный `packages.adb`. В режиме публикации пакеты, индексы и открытые ключи
   загружаются на GitHub Pages после проверки подписей обоих форматов.

## Как подключить фид

Команды выполняются по SSH на роутере. Они подходят для устройства, для архитектуры которого
доступен опубликованный фид. Скрипты берут архитектуру пакетов из `DISTRIB_ARCH`
в `/etc/openwrt_release`. Например, для NanoPi R5C это `aarch64_generic`.

| OpenWrt | Фид | Открытый ключ |
| --- | --- | --- |
| 24.10 (`opkg`) | `https://2grey.github.io/splify2-feed/24.10/<arch>` | `https://2grey.github.io/splify2-feed/keys/splify2-feed.pub` |
| 25.12 (`apk`) | `https://2grey.github.io/splify2-feed/25.12/<arch>/packages.adb` | `https://2grey.github.io/splify2-feed/keys/splify2-feed.pem` |

### OpenWrt 24.10 · opkg

```sh
(
  set -e
  . /etc/openwrt_release
  base='https://2grey.github.io/splify2-feed'
  feed="src/gz splify2 $base/24.10/${DISTRIB_ARCH:?}"
  key=$(mktemp)
  trap 'rm -f "$key"' EXIT

  wget -O "$key" "$base/keys/splify2-feed.pub"
  opkg-key add "$key"
  if ! grep -Fxq "$feed" /etc/opkg/customfeeds.conf 2>/dev/null; then
    printf '%s\n' "$feed" >> /etc/opkg/customfeeds.conf
  fi
  opkg update
  opkg install steer-core splify2
)
```

### OpenWrt 25.12 · apk

```sh
(
  set -e
  . /etc/openwrt_release
  base='https://2grey.github.io/splify2-feed'
  feed="$base/25.12/${DISTRIB_ARCH:?}/packages.adb"
  key=$(mktemp)
  trap 'rm -f "$key"' EXIT

  wget -O "$key" "$base/keys/splify2-feed.pem"
  mkdir -p /etc/apk/keys /etc/apk/repositories.d
  cp "$key" /etc/apk/keys/splify2-feed.pem
  printf '%s\n' "$feed" > /etc/apk/repositories.d/splify2-feed.list
  apk update
  apk add steer-core splify2
)
```

Модули ядра и другие зависимости `steer-core` устанавливаются из штатных фидов вашего релиза OpenWrt.

### Attended Sysupgrade (ASU)

Если вы администрируете ASU, добавьте URL в существующий массив `repository_allow_list`.

```toml
"https://2grey.github.io/splify2-feed/",
```

В OpenWrt 25.12 параметр `--repositories-mode append` передаёт фид и открытый ключ на сервер
сборки. В OpenWrt 24.10 для штатного клиента добавьте IPK-фид и ключ в серверный ImageBuilder.
[Инструкция по ASU](https://github.com/2Grey/awg-openwrt/blob/master/docs/attended-sysupgrade.md)
