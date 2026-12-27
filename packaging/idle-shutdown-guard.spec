Name:           idle-shutdown-guard
Version:        0.2.3
Release:        3%{?dist}
Summary:        User-session idle shutdown guard
%{!?_userunitdir:%global _userunitdir %{_prefix}/lib/systemd/user}

License:        MIT
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch
BuildRequires:  systemd-rpm-macros
Requires:       python3 >= 3.7
Requires:       python3-gobject
Requires:       gtk3
Requires:       systemd
Suggests:       xprintidle

%description
Small user-session service that watches desktop idle time after a configured
hour, warns the user, allows postponing shutdown, and powers off the computer
when the warning is ignored.

%prep
%setup -q

%build

%install
install -Dpm0755 src/idle-shutdown-guard \
  %{buildroot}%{_bindir}/idle-shutdown-guard
install -Dpm0644 config/config.ini \
  %{buildroot}%{_sysconfdir}/idle-shutdown-guard/config.ini
install -Dpm0644 systemd/idle-shutdown-guard.service \
  %{buildroot}%{_userunitdir}/idle-shutdown-guard.service
install -Dpm0644 icons/idle-shutdown-guard.svg \
  %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/idle-shutdown-guard.svg
install -Dpm0644 desktop/idle-shutdown-guard.desktop \
  %{buildroot}%{_sysconfdir}/xdg/autostart/idle-shutdown-guard.desktop
install -Dpm0644 desktop/idle-shutdown-guard-settings.desktop \
  %{buildroot}%{_datadir}/applications/idle-shutdown-guard-settings.desktop

%files
%{_bindir}/idle-shutdown-guard
%config(noreplace) %{_sysconfdir}/idle-shutdown-guard/config.ini
%{_userunitdir}/idle-shutdown-guard.service
%{_datadir}/icons/hicolor/scalable/apps/idle-shutdown-guard.svg
%{_sysconfdir}/xdg/autostart/idle-shutdown-guard.desktop
%{_datadir}/applications/idle-shutdown-guard-settings.desktop

%changelog
* Mon Dec 28 2026 Codex <codex@example.invalid> - 0.2.3-3
- Recheck idle state, prevent duplicate monitors and update GTK dialogs.

* Tue Jun 16 2026 Codex <codex@example.invalid> - 0.2.3-2
- Change default monitoring start hour to 19:00.

* Tue Jun 16 2026 Codex <codex@example.invalid> - 0.2.3-1
- Fix monitoring schedule: continue overnight and pause from 07:00 to 16:59.

* Mon Jun 01 2026 Codex <codex@example.invalid> - 0.2.2-1
- Add XDG autostart entry for RedADM desktop deployment.

* Mon Jun 01 2026 Codex <codex@example.invalid> - 0.2.1-1
- Add RPM and DEB release package automation.

* Mon Jun 01 2026 Codex <codex@example.invalid> - 0.2.0-1
- Add tray icon and graphical settings form.

* Mon Jun 01 2026 Codex <codex@example.invalid> - 0.1.0-1
- Initial package.
