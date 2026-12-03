# splify2-feed

Неофициальный фид пакетов `splify2` и `steer-core` для OpenWrt 24.10 и 25.12.
GitHub Actions каждые шесть часов читает [манифест релизов](https://github.com/splify2/releases/blob/main/version.json),
выбирает стабильные версии, проверяет размер и SHA-256 каждого пакета и подписывает индексы.
Сборку также можно запустить вручную на вкладке **Actions**.
Набор архитектур определяется по пакетам `steer-core`, доступным в соответствующем формате.

## Адреса после публикации

| OpenWrt | Фид | Открытый ключ |
| --- | --- | --- |
| 24.10 (`opkg`) | `https://2grey.github.io/splify2-feed/24.10/<arch>/` | `https://2grey.github.io/splify2-feed/keys/splify2-feed.pub` |
| 25.12 (`apk`) | `https://2grey.github.io/splify2-feed/25.12/<arch>/packages.adb` | `https://2grey.github.io/splify2-feed/keys/splify2-feed.pem` |

Укажите архитектуру пакетов OpenWrt, например `aarch64_generic` для NanoPi R5C.
Для собственной инсталляции ASU добавьте `https://2grey.github.io/splify2-feed/` в
`repository_allow_list`. В OpenWrt 25.12 `owut --repositories-mode append` передаёт фид и ключ на
сервер. Для штатного клиента OpenWrt 24.10 внешний IPK-фид и ключ нужно добавить в серверный
ImageBuilder.

Для установки панели и ядра явно укажите оба пакета, `splify2` и `steer-core`.
Зависимости ядра, включая модули, берутся из штатных фидов соответствующего релиза OpenWrt.

## Публикация

По умолчанию workflow проверяет сборку с временными ключами. Публикация пакетов требует права
на их распространение. Панель [splify2](https://github.com/splify2/splify2) предоставляется
разработчиками в релизах, а в репозитории панели отсутствует лицензия на распространение.

Для публикации используйте **Settings → Pages → Source → GitHub Actions**. Добавьте постоянные
ключи как [секреты GitHub Actions](https://docs.github.com/en/actions/security-for-github-actions/security-guides/using-secrets-in-github-actions).

| Секрет | Содержимое |
| --- | --- |
| `FEED_APK_PRIVATE_KEY` | Закрытый ключ PEM, например сгенерированный `openssl ecparam -name prime256v1 -genkey -noout` |
| `FEED_USIGN_PRIVATE_KEY` | Закрытый ключ из `usign -G -s splify2-feed.sec -p splify2-feed.pub` |
| `FEED_USIGN_PUBLIC_KEY` | Открытый ключ из той же пары |

Задайте переменную репозитория `PUBLISH_FEED=true` и запустите workflow. GitHub Pages получает
оба фида одной сборкой после проверки подписей. Открытый ключ APK выводится из закрытого ключа
и публикуется вместе с открытым ключом IPK.
