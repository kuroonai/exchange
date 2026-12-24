; Inno Setup script for the Windows installer.
; Build the app first (python packaging/build.py), then:
;   ISCC /DAppVersion=1.0.2 packaging\installer.iss

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{8C1B5E0E-6C0B-4E55-9A52-3D1D9F6F7A21}
AppName=Extension Changer
AppVersion={#AppVersion}
AppPublisher=Naveen Vasudevan
AppPublisherURL=https://github.com/kuroonai/exchange
AppSupportURL=https://github.com/kuroonai/exchange/issues
DefaultDirName={autopf}\Extension Changer
DisableProgramGroupPage=yes
LicenseFile=..\LICENSE
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\dist
OutputBaseFilename=ExtensionChanger-{#AppVersion}-windows-x64-setup
SetupIconFile=..\src\extension_changer\resources\icon.ico
UninstallDisplayIcon={app}\extension-changer.exe
Compression=lzma2
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\build\nuitka\app\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Extension Changer"; Filename: "{app}\extension-changer.exe"
Name: "{autodesktop}\Extension Changer"; Filename: "{app}\extension-changer.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\extension-changer.exe"; Description: "{cm:LaunchProgram,Extension Changer}"; Flags: nowait postinstall skipifsilent
