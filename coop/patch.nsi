Unicode true
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "nsDialogs.nsh"
!include "FileFunc.nsh"
!include "${W}/sums.nsh"
; For Hogs of War with the HD mod 1.0: two people against the computer over the network, and the address of the server.
; In ddraw.dll of the mod: both Ctrl keys fire (2 bytes), and the camera distance no longer tilts the camera (3 instructions),
; which made the sight of a mortar or a rocket launcher look at the ground.
; Silent: Hogs-Coop-Patch.exe /S [/SERVER=address] [/NAME=player] [/D=game folder]
Name "Hogs of War HD Co-op"
OutFile "${OUT}"
RequestExecutionLevel admin
SetCompressor zlib
InstallDir ""
!define MUI_ICON "icon.ico"
!define MUI_WELCOMEPAGE_TITLE "Hogs of War HD Co-op"
!define MUI_WELCOMEPAGE_TEXT "$(T_WELCOME)"
!define MUI_DIRECTORYPAGE_TEXT_TOP "$(T_DIR)"
!define MUI_FINISHPAGE_TITLE "$(T_DONE)"
!define MUI_FINISHPAGE_TEXT "$(T_FINISH)"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
Page custom NetPage NetLeave
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_LANGUAGE "English"
!insertmacro MUI_LANGUAGE "Russian"
!macro T NAME EN RU
  LangString ${NAME} ${LANG_ENGLISH} "${EN}"
  LangString ${NAME} ${LANG_RUSSIAN} "${RU}"
!macroend
!insertmacro T T_WELCOME "Adds network battles of two people against the computer, fire on Ctrl, and a mortar sight that no longer looks at the ground. Your saves, pictures and other settings stay as they are.$\r$\n$\r$\nThe other player needs the same patch.$\r$\n$\r$\nClose the game first." "Патч добавляет бой по сети вдвоём против компьютера, выстрел на Ctrl и исправляет прицел миномёта, который смотрел в землю. Сохранения, картинки и остальные настройки не меняются.$\r$\n$\r$\nТакой же патч нужен и второму игроку.$\r$\n$\r$\nСначала закройте игру."
!insertmacro T T_DIR "The folder of Hogs of War with the HD mod 1.0 installed." "Папка Hogs of War, куда уже установлен HD-мод 1.0."
!insertmacro T T_DONE "Done" "Готово"
!insertmacro T T_FINISH "The computer teams appear when one player takes Tommy's Trotters and the other Garlic Grunts.$\r$\n$\r$\nAny other nations give the usual battle against each other." "Боты появятся, когда один игрок берёт «Пятачок Томми», а другой «Хряк Гарлик».$\r$\n$\r$\nС любыми другими нациями будет обычный бой друг против друга."
!insertmacro T T_NET "Network" "Игра по сети"
!insertmacro T T_NETSUB "Leave a line empty to keep what the game has now." "Пустая строка: оставить как сейчас в игре."
!insertmacro T T_ADDR "Address of the computer where hogs-server.py runs (this one: 127.0.0.1)" "Адрес компьютера, где запущен hogs-server.py (этот же: 127.0.0.1)"
!insertmacro T T_NAME "Your name in the game (up to 15 Latin letters)" "Ваше имя в игре (до 15 латинских букв)"
!insertmacro T E_NOGAME "Hogs of War is not in this folder." "В этой папке нет Hogs of War."
!insertmacro T E_OTHER "This is not the game with the HD mod 1.0. Install the mod first. Nothing was changed." "Это не игра с HD-модом 1.0. Сначала установите мод. Игра не изменена."
!insertmacro T E_WRITE "The file could not be written. Close the game and try again." "Не удалось записать файл. Закройте игру и попробуйте снова."
!insertmacro T E_INI "The network settings could not be written. The game itself is patched." "Настройки сети не записались. Сама игра уже с патчем."
!insertmacro T T_HAS "The patch is already there." "Патч уже стоит."
!insertmacro T T_NOKEY "This ddraw.dll is not one the patch knows: Ctrl and the sight stay as they were." "Незнакомая версия ddraw.dll: Ctrl и прицел остались как были."
!insertmacro T E_KEY "ddraw.dll could not be changed (Ctrl, the sight). The game itself is patched." "Не удалось изменить ddraw.dll (Ctrl и прицел). Сама игра уже с патчем."
Var Bin
Var Exe
Var Server
Var Player
Var H1
Var H2
!macro FAIL CODE TEXT
  SetErrorLevel ${CODE}
  MessageBox MB_ICONSTOP "${TEXT}" /SD IDOK
  Abort "${TEXT}"
!macroend
; $3 = 0 when the SHA-256 of $1 is $2
Function CheckSum
  nsExec::ExecToStack '"$Bin\cmd.exe" /c ""$Bin\certutil.exe" -hashfile "$1" SHA256 | "$Bin\findstr.exe" /i $2"'
  Pop $3
  Pop $4
FunctionEnd
; five bytes at AT become a nop: a store of the camera's tilt in zoom_camera()
!macro NOP AT
      FileSeek $0 ${AT}
      FileWriteByte $0 15
      FileWriteByte $0 31
      FileWriteByte $0 68
      FileWriteByte $0 0
      FileWriteByte $0 0
!macroend
; ddraw.dll with the checksum OLD, or V11 = the same after version 1.1 of this patch.
; AT = the first of two bytes: Ctrl as another key to fire (5) and not to look through the sight (8). A, B, C: see NOP.
!macro DDRAW OLD V11 AT A B C NEW
  StrCpy $1 "$INSTDIR\ddraw.dll"
  StrCpy $7 "$INSTDIR\ddraw.dll.before-coop"
  StrCpy $2 ${OLD}
  Call CheckSum
  ${If} $3 != 0
    StrCpy $2 ${V11}
    Call CheckSum
    ${If} $3 == 0
    ${AndIf} ${FileExists} "$7"
      StrCpy $7 "$INSTDIR\ddraw.dll.v11" ; the mod's own file is kept already
    ${EndIf}
  ${EndIf}
  ${If} $3 == 0
    ClearErrors
    CopyFiles /SILENT "$1" "$1.new"
    FileOpen $0 "$1.new" a
    ${IfNot} ${Errors}
      FileSeek $0 ${AT}
      FileWriteByte $0 5
      FileSeek $0 1 CUR
      FileWriteByte $0 5
      !insertmacro NOP ${A}
      !insertmacro NOP ${B}
      !insertmacro NOP ${C}
      FileClose $0
    ${EndIf}
    StrCpy $1 "$INSTDIR\ddraw.dll.new"
    StrCpy $2 ${NEW}
    Call CheckSum
    ${If} $3 != 0
      Delete "$1"
      !insertmacro FAIL 9 "$(E_KEY)"
    ${EndIf}
    Delete "$7"
    ClearErrors
    Rename "$INSTDIR\ddraw.dll" "$7"
    ${If} ${Errors}
      Delete "$1"
      !insertmacro FAIL 9 "$(E_KEY)"
    ${EndIf}
    Rename "$1" "$INSTDIR\ddraw.dll"
    ${If} ${Errors}
      Rename "$7" "$INSTDIR\ddraw.dll"
      !insertmacro FAIL 9 "$(E_KEY)"
    ${EndIf}
    Delete "$INSTDIR\ddraw.dll.v11"
    Goto keys_done
  ${EndIf}
  StrCpy $2 ${NEW}
  Call CheckSum
  ${If} $3 == 0
    Goto keys_done
  ${EndIf}
!macroend
Function .onInit
  StrCpy $Bin "$SYSDIR"
  ${GetParameters} $0
  ClearErrors
  ${GetOptions} $0 "/SERVER=" $Server
  ClearErrors
  ${GetOptions} $0 "/NAME=" $Player
  ${If} $INSTDIR != ""
    Return
  ${EndIf}
  ReadRegStr $0 HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\HogsOfWarHD" "InstallLocation"
  ${If} $0 == ""
    ReadRegStr $0 HKLM "Software\GOG.com\Games\1207665593" "path"
  ${EndIf}
  ${If} $0 == ""
    StrCpy $0 "$PROGRAMFILES32\Steam\steamapps\common\HogsofWar"
  ${EndIf}
  StrCpy $INSTDIR $0
FunctionEnd
Function NetPage
  !insertmacro MUI_HEADER_TEXT "$(T_NET)" "$(T_NETSUB)"
  nsDialogs::Create 1018
  Pop $0
  ${NSD_CreateLabel} 0 0 100% 20u "$(T_ADDR)"
  Pop $0
  ${NSD_CreateText} 0 22u 60% 12u "$Server"
  Pop $H1
  ${NSD_CreateLabel} 0 48u 100% 12u "$(T_NAME)"
  Pop $0
  ${NSD_CreateText} 0 62u 60% 12u "$Player"
  Pop $H2
  ${NSD_SetTextLimit} $H2 15
  nsDialogs::Show
FunctionEnd
Function NetLeave
  ${NSD_GetText} $H1 $Server
  ${NSD_GetText} $H2 $Player
FunctionEnd
Section
  StrCpy $Exe "$INSTDIR\warhogs_.exe"
  ${If} ${FileExists} "$INSTDIR\HogsHD.exe"
    StrCpy $Exe "$INSTDIR\HogsHD.exe"
  ${EndIf}
  ${IfNot} ${FileExists} "$Exe"
    !insertmacro FAIL 2 "$(E_NOGAME)"
  ${EndIf}
  StrCpy $1 $Exe
  StrCpy $2 ${NEW}
  Call CheckSum
  ${If} $3 == 0
    DetailPrint "$(T_HAS)"
    Goto settings
  ${EndIf}
  StrCpy $2 ${OLD0}
  Call CheckSum
  ${If} $3 != 0
    StrCpy $2 ${OLD}
    Call CheckSum
  ${EndIf}
  ${If} $3 != 0
    !insertmacro FAIL 3 "$(E_OTHER)"
  ${EndIf}
  ; a copy is changed and checked first, the game's own file is replaced last
  ClearErrors
  CopyFiles /SILENT "$Exe" "$Exe.new"
  InitPluginsDir
  File "/oname=$PLUGINSDIR\tail.bin" "${W}/tail.bin"
  FileOpen $0 "$Exe.new" a
  ${If} ${Errors}
    Delete "$Exe.new"
    !insertmacro FAIL 4 "$(E_WRITE)"
  ${EndIf}
  !include "${W}/bytes.nsh"
  FileSeek $0 ${OLDSIZE}
  FileOpen $5 "$PLUGINSDIR\tail.bin" r
  ${Do}
    ClearErrors
    FileReadByte $5 $6
    ${If} ${Errors}
      ${ExitDo}
    ${EndIf}
    FileWriteByte $0 $6
  ${Loop}
  FileClose $5
  FileClose $0
  StrCpy $1 "$Exe.new"
  StrCpy $2 ${NEW}
  Call CheckSum
  ${If} $3 != 0
    Delete "$Exe.new"
    !insertmacro FAIL 5 "$(E_WRITE)"
  ${EndIf}
  Delete "$Exe.before-coop"
  ClearErrors
  Rename "$Exe" "$Exe.before-coop"
  ${If} ${Errors}
    Delete "$Exe.new"
    !insertmacro FAIL 6 "$(E_WRITE)"
  ${EndIf}
  Rename "$Exe.new" "$Exe"
  ${If} ${Errors}
    Rename "$Exe.before-coop" "$Exe"
    !insertmacro FAIL 7 "$(E_WRITE)"
  ${EndIf}
  settings:
  ClearErrors
  ${If} $Server != ""
    WriteINIStr "$INSTDIR\hogs.ini" "Network" "Server" "$Server"
  ${EndIf}
  ${If} $Player != ""
    WriteINIStr "$INSTDIR\hogs.ini" "Network" "Name" "$Player"
  ${EndIf}
  ${If} ${Errors}
    !insertmacro FAIL 8 "$(E_INI)"
  ${EndIf}
  ; the mod 1.0, and a later test build of it
  !insertmacro DDRAW bd66f5c383790fc9c81b962e2b595f74ff9448e130e59550ccc18cd2f8d22fd9 c12ee6a13194b0e013a8349a8272421e8d97ce0c593b42552806bf7d4ebcdb80 524590 263617 263985 264337 76f6d5ea0bf047c603f01a85a0558a5699940c85ae5d54c09efcbb8adfe70d7c
  !insertmacro DDRAW 88c20c0cc01f115fad7c6fab6f2ff28705d29662da5d5f52cc7fe540deddffd5 44dd5d4fe83e9c368411ea17cc4d37395eff8b13b34def284c8037b81457e4a0 511078 270481 270753 271041 b15115521762d9795348a41c7402c3d31be7f3232378fffe1898c4b9b305d313
  DetailPrint "$(T_NOKEY)"
  keys_done:
SectionEnd
