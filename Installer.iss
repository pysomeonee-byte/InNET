[Setup]
AppName=InNET
AppVersion=0.4
AppPublisher=PySomeonee
DefaultDirName={localappdata}\InNET
DefaultGroupName=InNET
OutputDir=installer_output
OutputBaseFilename=InNET_Setup_0.4
SetupIconFile=logo.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
UninstallDisplayIcon={app}\InNET.exe

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "dist\InNET\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\InNET"; Filename: "{app}\InNET.exe"
Name: "{group}\{cm:UninstallProgram,InNET}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\InNET"; Filename: "{app}\InNET.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\InNET.exe"; Description: "{cm:LaunchProgram,InNET}"; Flags: nowait postinstall skipifsilent