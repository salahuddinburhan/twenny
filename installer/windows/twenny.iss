; Inno Setup script for the Windows installer. Run through installer/build.py, which passes:
;   /DAppVersion=1.0.0 /DSourceDir=build\pyinstaller\Twenny /DOutputDir=dist /DIconFile=installer\assets\icon.ico
; Installs for the current user only (no administrator rights needed).

#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif

[Setup]
AppId={{6B2F7E8C-3D14-4C5A-9E4B-2B7A1C0D9F11}
AppName=Twenny
AppVersion={#AppVersion}
AppPublisher=Twenny team
DefaultDirName={localappdata}\Programs\Twenny
DefaultGroupName=Twenny
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir={#OutputDir}
OutputBaseFilename=Twenny-{#AppVersion}-Windows-Setup
SetupIconFile={#IconFile}
UninstallDisplayIcon={app}\Twenny.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Shortcuts:"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Twenny"; Filename: "{app}\Twenny.exe"
Name: "{group}\Uninstall Twenny"; Filename: "{uninstallexe}"
Name: "{userdesktop}\Twenny"; Filename: "{app}\Twenny.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Twenny.exe"; Description: "Start Twenny now"; Flags: nowait postinstall skipifsilent

[Code]
// The player's data (settings.json with their key, the game database, the log) lives in %APPDATA%\Twenny,
// outside the install folder, so updates keep it. Removing it is the player's choice; the default is No.
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  DataDir: String;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    DataDir := ExpandConstant('{userappdata}\Twenny');
    if DirExists(DataDir) then
      if MsgBox('Also remove my data?' + #13#10 + #13#10 +
                'This deletes your saved OpenAI key, accounts, games and scores in:' + #13#10 + DataDir,
                mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
        DelTree(DataDir, True, True, True);
  end;
end;
