[Setup]
AppId=AnujKumarSharma.KernSight
AppName=KernSight
AppVersion=1.0.0
AppPublisher=Anuj Kumar Sharma
VersionInfoVersion=1.0.0.0
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\KernSight
DisableDirPage=no
DefaultGroupName=KernSight
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
SetupIconFile=k.ico
UninstallDisplayIcon={app}\KernSightDesktop.exe
OutputDir=..\..\dist
OutputBaseFilename=KernSight-Setup-Windows-x64
Compression=lzma2/fast
SolidCompression=yes
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked
[Files]
Source: "..\..\dist\KernSight\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\KernSight"; Filename: "{app}\KernSightDesktop.exe"
Name: "{userdesktop}\KernSight"; Filename: "{app}\KernSightDesktop.exe"; Tasks: desktopicon
