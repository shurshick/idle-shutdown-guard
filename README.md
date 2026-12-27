# idle-shutdown-guard

Небольшая пользовательская служба для RPM-based Linux систем. После заданного
часа она проверяет неактивность пользователя. Если пользователь неактивен
час, появляется окно предупреждения. Выключение можно отложить на час. Если
за 5 минут его не отложить, запускается команда выключения.

## Как это работает

- Служба запускается в пользовательской systemd-сессии.
- Если доступен GTK, программа показывает иконку в системном трее. Через меню
  можно открыть статус, изменить настройки, запустить проверку вручную или
  выйти из программы.
- При установке пакета добавляется XDG-autostart файл, поэтому программа
  запускается в графической сессии пользователя автоматически.
- Активность определяется через `xprintidle` на X11, если он установлен.
- Если `xprintidle` недоступен, используется `systemd-logind`.
- Предупреждение требует GTK 3 и графического сеанса. Без них выключения нет.
  Закрытие окна или Esc равнозначны отсрочке. Кнопка «Выключить сейчас»
  не ждёт окончания таймера. По тайм-ауту программа ещё раз проверяет
  простой, расписание и настройки. Ручная проверка не обходит ограничения.
- После отсрочки служба не выключает компьютер только по таймеру. Когда
  отсрочка закончилась, она снова проверяет реальную неактивность: если
  активности не было, предупреждение появится снова; если пользователь работал,
  отсчёт неактивности начинается заново.
- Выключение по умолчанию выполняется командой:

```bash
systemctl poweroff --ignore-inhibitors
```

## Настройка

Системный конфиг:

```text
/etc/idle-shutdown-guard/config.ini
```

Пользовательский конфиг, который перекрывает системный:

```text
~/.config/idle-shutdown-guard/config.ini
```

Пример:

```ini
[settings]
tray_enabled = yes
begin_hour = 19
idle_minutes = 60
warning_timeout_minutes = 5
defer_minutes = 60
check_interval_seconds = 60
shutdown_command = systemctl poweroff --ignore-inhibitors
```

`begin_hour = 19` означает, что проверка начинается с 19:00 и продолжается
ночью. С 07:00 до 16:59 мониторинг всегда выключен независимо от этой
настройки.

`tray_enabled = yes` включает иконку в трее. Без трея откройте «Настройки
автовыключения» из меню приложений или запустите `idle-shutdown-guard --settings`.
Сохранённые изменения применяются автоматически. Старт в диапазоне 07:00–16:59
переносится на 17:00. При старте в 01:00–06:00 мониторинг идёт с указанного
часа до 07:00 и с 17:00 до полуночи.

Настройки из формы сохраняются в:

```text
~/.config/idle-shutdown-guard/config.ini
```

## Ручная установка без RPM

```bash
sudo install -Dpm0755 src/idle-shutdown-guard /usr/bin/idle-shutdown-guard
sudo install -Dpm0644 config/config.ini /etc/idle-shutdown-guard/config.ini
sudo install -Dpm0644 systemd/idle-shutdown-guard.service /usr/lib/systemd/user/idle-shutdown-guard.service
sudo install -Dpm0644 desktop/idle-shutdown-guard.desktop /etc/xdg/autostart/idle-shutdown-guard.desktop
sudo install -Dpm0644 icons/idle-shutdown-guard.svg /usr/share/icons/hicolor/scalable/apps/idle-shutdown-guard.svg
sudo install -Dpm0644 desktop/idle-shutdown-guard-settings.desktop /usr/share/applications/idle-shutdown-guard-settings.desktop
```

Достаточно заново войти в графический сеанс. Служба systemd нужна только
как альтернатива XDG-автозапуску.

## Сборка RPM

RPM и DEB можно собрать одной командой на Linux-машине с `rpmbuild` и
`dpkg-deb`:

```bash
bash scripts/build-packages.sh 0.2.3
```

Готовые файлы появятся в `dist/`.

Ручной вариант для RPM:

```bash
mkdir -p ~/rpmbuild/SOURCES
tar --transform 's,^,idle-shutdown-guard-0.2.3/,' \
  -czf ~/rpmbuild/SOURCES/idle-shutdown-guard-0.2.3.tar.gz \
  src config desktop icons systemd packaging
rpmbuild -ba packaging/idle-shutdown-guard.spec
```

## GitHub Release

Workflow `.github/workflows/release-packages.yml` собирает установочный `.rpm`,
`.deb` и архив исходников, затем прикладывает их к GitHub Release. Он
запускается автоматически при пуше тега `v*`, либо вручную через
`workflow_dispatch` с номером версии.

## RedADM и RedOS 8

RPM-пакет можно распространять на RedOS 8 через RedADM. Памятка лежит в
`docs/redadm-redos8.md`.

## Проверка

Автотесты с GTK: `xvfb-run -a python3 -m pytest -q`. Команда выключения
в тестах подменена.

Для теста можно временно поставить:

```ini
[settings]
tray_enabled = yes
begin_hour = 0
idle_minutes = 1
warning_timeout_minutes = 1
defer_minutes = 1
shutdown_command = notify-send "Тест выключения" "Команда выключения не запускалась"
```

После проверки верните настоящую команду выключения.
