; Inno Setup script for iTidy - iPhone Home Screen Organizer
; Checks for Apple Mobile Device Service (iTunes / Apple Devices) during install

[Setup]
AppId={{8D7E4E21-6B4A-4C93-9F1A-2B9E5C1D0A77}
AppName=iTidy - iPhone 桌面整理大师
AppVersion=1.0.0
AppPublisher=KevinStudio
DefaultDirName={autopf}\iTidy
DefaultGroupName=iTidy
OutputDir=dist
OutputBaseFilename=iTidy-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式 (Create a desktop shortcut)"; GroupDescription: "附加选项:"

[Files]
Source: "dist\iTidy.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\iTidy - iPhone 桌面整理大师"; Filename: "{app}\iTidy.exe"
Name: "{autodesktop}\iTidy - iPhone 桌面整理大师"; Filename: "{app}\iTidy.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\iTidy.exe"; Description: "立即启动 iTidy 并检测连接环境"; Flags: nowait postinstall skipifsilent

[Code]
function HasAppleDriver(): Boolean;
var
  ResultCode: Integer;
begin
  Result := Exec(ExpandConstant('{sys}\sc.exe'), 'query "Apple Mobile Device Service"', '', SW_HIDE, ewWaitUntilTerminated, ResultCode) and (ResultCode = 0);
end;

function InitializeSetup(): Boolean;
var
  Ans: Integer;
  ErrCode: Integer;
begin
  Result := True;
  if not HasAppleDriver() then
  begin
    Ans := MsgBox(
      '未检测到苹果设备驱动（Apple Mobile Device Service / iTunes）。' + #13#10 +
      '连接 iPhone 需要先安装苹果官方「Apple Devices」或「iTunes」。' + #13#10 + #13#10 +
      '是否现在打开微软商店安装「Apple Devices」？（你也可以先点“否”继续安装 iTidy，启动后软件内同样提供一键引导）',
      mbConfirmation, MB_YESNO);
    if Ans = IDYES then
      ShellExec('open', 'ms-windows-store://pdp/?ProductId=9NP83LWLPZ9K', '', '', SW_SHOWNORMAL, ewNoWait, ErrCode);
  end;
end;
