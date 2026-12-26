; Das Setup der Omoio Werkstatt: eine Exe, die alles in einen Ordner legt.
; Gebaut von werkstatt/bauen.sh mit makensis. Braucht /DPAKET=<Ordner des
; fertigen Pakets> und /DAUS=<Zieldatei>.
;
; Regel für jede Zeile hier: Das richtige Omoio (%LOCALAPPDATA%\Omoio und
; %APPDATA%\Omoio) wird nie geschrieben und nie gelöscht. Darum ist dieses
; Setup ein eigenes und nicht das von Omoio, dessen Entfernen genau dort
; aufräumt. Beendet wird auch nichts: läuft die Werkstatt, wird gefragt.

Unicode true
ManifestDPIAware true
SetCompressor /SOLID lzma
RequestExecutionLevel user

!include MUI2.nsh
!include LogicLib.nsh
!include FileFunc.nsh
!include WordFunc.nsh

!define NAME "Omoio Werkstatt"
!define EXE "Omoio-Werkstatt.exe"
!define UNKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\OmoioWerkstatt"
!define MARKE "werkstatt-setup.txt"
!ifndef FASSUNG
  !define FASSUNG "1.0.0"
!endif

Name "${NAME}"
Var Titel
Var Text
Var Schluss
OutFile "${AUS}"
InstallDir "$LOCALAPPDATA\Programs\${NAME}"
; Beim zweiten Mal steht der Ordner vom ersten Mal da.
InstallDirRegKey HKCU "${UNKEY}" "InstallLocation"
BrandingText "${NAME} ${FASSUNG}"
VIProductVersion "${FASSUNG}.0"
VIAddVersionKey /LANG=0 "ProductName" "${NAME}"
VIAddVersionKey /LANG=0 "FileDescription" "${NAME} Setup"
VIAddVersionKey /LANG=0 "FileVersion" "${FASSUNG}"
VIAddVersionKey /LANG=0 "ProductVersion" "${FASSUNG}"
VIAddVersionKey /LANG=0 "LegalCopyright" "MIT, siehe Lizenz-Omoio.txt"

!define MUI_ICON "${SYMBOL}"
!define MUI_UNICON "${SYMBOL}"
!define MUI_WELCOMEFINISHPAGE_BITMAP "seite.bmp"
!define MUI_UNWELCOMEFINISHPAGE_BITMAP "seite.bmp"
!define MUI_ABORTWARNING

!define MUI_WELCOMEPAGE_TITLE "$Titel"
!define MUI_WELCOMEPAGE_TEXT "$Text"
!define ERSTES_MAL "Die Werkstatt läuft neben deinem normalen Omoio und bringt Mods in Skylanders SWAP Force. Dein Omoio und deine Spielstände dort bleiben, wie sie sind.$\r$\n$\r$\nDu brauchst:$\r$\n- das normale Omoio, in dem SWAP Force für die PS3 (BLES01860) schon läuft$\r$\n- etwa 15 GB freien Platz$\r$\n$\r$\nDas Spiel selbst ist nicht dabei."
!insertmacro MUI_PAGE_WELCOME

!define MUI_DIRECTORYPAGE_TEXT_TOP "In diesen Ordner kommt alles, auch die ausgepackte Kopie des Spiels (etwa 15 GB). Du kannst den Vorschlag lassen oder einen anderen Ordner wählen, zum Beispiel auf einem größeren Laufwerk."
!define MUI_PAGE_CUSTOMFUNCTION_LEAVE OrdnerPruefen
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES

!define MUI_FINISHPAGE_TITLE "Fertig installiert"
!define MUI_FINISHPAGE_TEXT "$Schluss"
!define SCHLUSS_NEU "Auf dem Desktop liegt jetzt „Omoio Werkstatt“.$\r$\n$\r$\nBeim ersten Start zeigt die Werkstatt, wo sie dein Spiel, den Emulator und deine Spielstände gefunden hat. Prüfe das und klicke auf „Jetzt einrichten“."
!define MUI_FINISHPAGE_RUN "$INSTDIR\Programm\${EXE}"
!define MUI_FINISHPAGE_RUN_TEXT "Omoio Werkstatt starten"
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!define MUI_COMPONENTSPAGE_NODESC
!define MUI_COMPONENTSPAGE_TEXT_TOP "Das Programm wird entfernt. Was du hier zusätzlich ankreuzt, wird gelöscht. Dein normales Omoio bleibt in jedem Fall unberührt."
!insertmacro MUI_UNPAGE_COMPONENTS
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "German"

; ---- Prüfen ----

; Legt 1 auf den Stapel, wenn $INSTDIR einer der Ordner des richtigen Omoio
; ist oder darin liegt.
!macro IST_OMOIO un
Function ${un}IstOmoio
  Push $0
  Push $1
  Push $2
  StrCpy $2 0
  GetFullPathName $0 "$INSTDIR"
  ${If} $0 == ""
    StrCpy $0 "$INSTDIR"
  ${EndIf}
  StrCpy $0 "$0\"
  StrLen $1 "$LOCALAPPDATA\Omoio\"
  StrCpy $1 $0 $1
  ${If} $1 == "$LOCALAPPDATA\Omoio\"
    StrCpy $2 1
  ${EndIf}
  StrLen $1 "$APPDATA\Omoio\"
  StrCpy $1 $0 $1
  ${If} $1 == "$APPDATA\Omoio\"
    StrCpy $2 1
  ${EndIf}
  StrCpy $0 $2
  Pop $2
  Pop $1
  Exch $0
FunctionEnd
!macroend
!insertmacro IST_OMOIO ""
!insertmacro IST_OMOIO "un."

; Der Grund, warum der Ordner nicht geht, oder nichts.
Function OrdnerFehler
  Call IstOmoio
  Pop $0
  ${If} $0 = 1
    Push "Das ist der Ordner deines normalen Omoio. Die Werkstatt braucht einen eigenen."
    Return
  ${EndIf}
  ; Ein Ordner, in dem schon anderes liegt, soll nicht vollgeräumt werden.
  ; Eine Werkstatt, auch eine ohne Setup hingelegte, wird aktualisiert.
  ${If} ${FileExists} "$INSTDIR\*.*"
  ${AndIfNot} ${FileExists} "$INSTDIR\Programm\${EXE}"
  ${AndIfNot} ${FileExists} "$INSTDIR\Programm\${MARKE}"
  ${AndIfNot} ${FileExists} "$INSTDIR\Programm\Daten\*.*"
    ${DirState} "$INSTDIR" $0
    ${If} $0 = 1
      Push "In diesem Ordner liegt schon etwas anderes. Wähle einen leeren oder neuen Ordner."
      Return
    ${EndIf}
  ${EndIf}
  ; Ohne Schreibrecht, etwa in C:\Programme, könnte die Werkstatt nie etwas
  ; ablegen.
  ClearErrors
  CreateDirectory "$INSTDIR\Programm"
  FileOpen $0 "$INSTDIR\Programm\probe.tmp" w
  ${If} ${Errors}
    RMDir "$INSTDIR\Programm"
    RMDir "$INSTDIR"
    Push "In diesen Ordner darf Windows ohne Administrator nichts schreiben. Wähle einen anderen, zum Beispiel unter Dokumente oder auf einem anderen Laufwerk."
    Return
  ${EndIf}
  FileClose $0
  Delete "$INSTDIR\Programm\probe.tmp"
  RMDir "$INSTDIR\Programm"
  RMDir "$INSTDIR"
  Push ""
FunctionEnd

Function OrdnerPruefen
  Call OrdnerFehler
  Pop $0
  ${If} $0 != ""
    MessageBox MB_OK|MB_ICONEXCLAMATION "$0"
    Abort
  ${EndIf}
  ; Ist das Spiel schon ausgepackt, braucht es den Platz nicht noch einmal.
  ${IfNot} ${FileExists} "$INSTDIR\Spiel\spiel-fertig.txt"
    ${GetRoot} "$INSTDIR" $1
    ClearErrors
    ${DriveSpace} "$1\" "/D=F /S=G" $0
    ${IfNot} ${Errors}
    ${AndIf} $0 < 15
      MessageBox MB_YESNO|MB_ICONQUESTION "Auf Laufwerk $1 sind nur $0 GB frei. Zum Einrichten braucht die Werkstatt etwa 15 GB.$\r$\n$\r$\nTrotzdem hier installieren?" IDYES weiter
      Abort
      weiter:
    ${EndIf}
  ${EndIf}
FunctionEnd

; Wartet, bis die Werkstatt zu ist: eine laufende exe lässt sich nicht zum
; Schreiben öffnen. Beendet wird sie nie von hier.
!macro WARTEN_BIS_ZU un
Function ${un}WartenBisZu
  Exch $0
  Push $1
  ${If} ${FileExists} "$0"
    nochmal:
    ClearErrors
    FileOpen $1 "$0" a
    ${If} ${Errors}
      IfSilent aufhoeren
      MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "Die Omoio Werkstatt läuft noch. Schließe sie, auch ein laufendes Spiel darin, und klicke auf „Wiederholen“." IDRETRY nochmal
      aufhoeren:
      SetErrorLevel 2
      Abort "Die Werkstatt läuft noch."
    ${EndIf}
    FileClose $1
  ${EndIf}
  Pop $1
  Pop $0
FunctionEnd
!macroend
!insertmacro WARTEN_BIS_ZU ""
!insertmacro WARTEN_BIS_ZU "un."

; Die Werkstatt zeichnet ihr Fenster mit WebView2. Windows 11 hat es, die
; meisten Windows 10 auch.
!define WV "{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
Function WebView
  ReadRegStr $0 HKLM "SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\${WV}" "pv"
  ${If} $0 == ""
    ReadRegStr $0 HKLM "SOFTWARE\Microsoft\EdgeUpdate\Clients\${WV}" "pv"
  ${EndIf}
  ${If} $0 == ""
    ReadRegStr $0 HKCU "Software\Microsoft\EdgeUpdate\Clients\${WV}" "pv"
  ${EndIf}
  ${If} $0 != ""
  ${AndIf} $0 != "0.0.0.0"
    Return
  ${EndIf}
  IfSilent 0 +2
    Return
  DetailPrint "Holt WebView2 von Microsoft ..."
  InitPluginsDir
  nsExec::Exec '"$SYSDIR\curl.exe" -L --fail -s -o "$PLUGINSDIR\webview2.exe" "https://go.microsoft.com/fwlink/p/?LinkId=2124703"'
  Pop $0
  ${If} $0 == 0
    ExecWait '"$PLUGINSDIR\webview2.exe" /silent /install' $0
  ${EndIf}
  ${If} $0 != 0
    MessageBox MB_OK|MB_ICONINFORMATION "Microsofts WebView2 fehlt und ließ sich nicht holen. Ohne WebView2 startet die Werkstatt nicht. Du bekommst es kostenlos bei Microsoft: Suche nach „WebView2 Runtime“."
  ${EndIf}
FunctionEnd

; ---- Installieren ----

; Ist schon eine Werkstatt da, sagt das Setup, dass es sie nur aktualisiert.
Function .onInit
  StrCpy $Titel "Omoio Werkstatt installieren"
  StrCpy $Text "${ERSTES_MAL}"
  StrCpy $Schluss "${SCHLUSS_NEU}"
  ReadRegStr $0 HKCU "${UNKEY}" "InstallLocation"
  ReadRegStr $1 HKCU "${UNKEY}" "DisplayVersion"
  ${If} $0 != ""
  ${AndIf} ${FileExists} "$0\Programm\${EXE}"
    StrCpy $Titel "Omoio Werkstatt aktualisieren"
    StrCpy $Text "Auf diesem PC ist schon die Fassung $1. Dieses Setup macht daraus die Fassung ${FASSUNG}.$\r$\n$\r$\nLösche vorher nichts. Lass den vorgeschlagenen Ordner stehen, dann bleiben Spiel, Spielstände, Favoriten, Einstellungen und eigene Mods erhalten.$\r$\n$\r$\nSchließe die Werkstatt, falls sie noch offen ist."
    StrCpy $Schluss "Die Werkstatt ist jetzt Fassung ${FASSUNG}. Du musst nichts neu einrichten."
  ${EndIf}
FunctionEnd

Section "Programm"
  ; Ohne Fenster hat die Ordnerseite nicht geprüft.
  ${If} ${Silent}
    Call OrdnerFehler
    Pop $0
    ${If} $0 != ""
      SetErrorLevel 3
      Abort "$0"
    ${EndIf}
  ${EndIf}
  Push "$INSTDIR\Programm\${EXE}"
  Call WartenBisZu
  Call WebView

  ; `Programm\Daten`, `Spiel`, `Sicherungen` und fremde Mods bleiben liegen.
  SetOverwrite on
  ClearErrors
  SetOutPath "$INSTDIR\Programm"
  File "${PAKET}/Programm/${EXE}"
  File "${PAKET}/Programm/WebView2Loader.dll"
  File "${PAKET}/Programm/Lizenz-Omoio.txt"
  SetOutPath "$INSTDIR"
  File "LIESMICH.txt"
  File "${PAKET}/Doku/Eigene Mods bauen.txt"
  SetOutPath "$INSTDIR\Eigene Mods"
  File /r "${PAKET}/Eigene Mods/*.*"
  ${If} ${Errors}
    SetErrorLevel 4
    Abort "Nicht alle Dateien ließen sich schreiben."
  ${EndIf}

  FileOpen $0 "$INSTDIR\Programm\${MARKE}" w
  FileWrite $0 "${FASSUNG}$\r$\n"
  FileClose $0
  WriteUninstaller "$INSTDIR\Programm\Entfernen.exe"

  ; Der Ordner, in dem eine Verknüpfung startet, ist der letzte SetOutPath.
  SetOutPath "$INSTDIR\Programm"
  CreateShortcut "$DESKTOP\${NAME}.lnk" "$INSTDIR\Programm\${EXE}"
  CreateShortcut "$SMPROGRAMS\${NAME}.lnk" "$INSTDIR\Programm\${EXE}"

  WriteRegStr HKCU "${UNKEY}" "DisplayName" "${NAME}"
  WriteRegStr HKCU "${UNKEY}" "DisplayVersion" "${FASSUNG}"
  WriteRegStr HKCU "${UNKEY}" "DisplayIcon" "$INSTDIR\Programm\${EXE}"
  WriteRegStr HKCU "${UNKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNKEY}" "UninstallString" '"$INSTDIR\Programm\Entfernen.exe"'
  WriteRegStr HKCU "${UNKEY}" "QuietUninstallString" '"$INSTDIR\Programm\Entfernen.exe" /S'
  WriteRegDWORD HKCU "${UNKEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNKEY}" "NoRepair" 1
SectionEnd

; ---- Entfernen ----

Section "un.Programm" UnProgramm
  SectionIn RO
  Push "$INSTDIR\Programm\${EXE}"
  Call un.WartenBisZu
  Push "$INSTDIR\Programm\Daten\rpcs3\rpcs3.exe"
  Call un.WartenBisZu
  Delete "$INSTDIR\Programm\${EXE}"
  Delete "$INSTDIR\Programm\WebView2Loader.dll"
  Delete "$INSTDIR\Programm\Lizenz-Omoio.txt"
  Delete "$INSTDIR\Programm\${MARKE}"
  Delete "$INSTDIR\Programm\Entfernen.exe"
  Delete "$INSTDIR\LIESMICH.txt"
  Delete "$INSTDIR\Eigene Mods bauen.txt"
  Delete "$INSTDIR\Eigene Mods\01 Rotes Hauptmenue\mod.json"
  RMDir "$INSTDIR\Eigene Mods\01 Rotes Hauptmenue"
  RMDir "$INSTDIR\Eigene Mods"
  ; Was Windows über das Fenster merkt, kann jederzeit weg.
  RMDir /r "$INSTDIR\Programm\Daten\Fenster"
  ; Nur Verknüpfungen, die hierher zeigen.
  ReadRegStr $0 HKCU "${UNKEY}" "InstallLocation"
  ${If} $0 == "$INSTDIR"
    Delete "$DESKTOP\${NAME}.lnk"
    Delete "$SMPROGRAMS\${NAME}.lnk"
    DeleteRegKey HKCU "${UNKEY}"
  ${EndIf}
SectionEnd

Section /o "un.Ausgepackte Kopie von SWAP Force (etwa 13 GB)" UnSpiel
  RMDir /r "$INSTDIR\Spiel\SWAP Force"
  RMDir /r "$INSTDIR\Spiel\Originale"
  Delete "$INSTDIR\Spiel\spiel-fertig.txt"
SectionEnd

Section /o "un.Spielstände, Figuren und Sicherungen der Werkstatt" UnDaten
  RMDir /r "$INSTDIR\Programm\Daten"
  RMDir /r "$INSTDIR\Sicherungen"
SectionEnd

; Leere Ordner gehen am Schluss. Ohne /r bleibt jeder, in dem noch etwas liegt.
Section "-un.Aufraeumen"
  RMDir "$INSTDIR\Spiel"
  RMDir "$INSTDIR\Programm"
  RMDir "$INSTDIR"
SectionEnd

Function un.onInit
  ; Das Entfernen liegt in `Programm`, die Werkstatt ist der Ordner darüber.
  ${un.GetParent} "$INSTDIR" $INSTDIR
  Call un.IstOmoio
  Pop $0
  ${If} $0 = 1
  ${OrIfNot} ${FileExists} "$INSTDIR\Programm\${MARKE}"
    MessageBox MB_OK|MB_ICONSTOP "Hier liegt keine Omoio Werkstatt. Es wurde nichts entfernt." /SD IDOK
    SetErrorLevel 3
    Quit
  ${EndIf}
  ; Für den Test und für eine Eingabezeile: /SPIEL und /DATEN kreuzen an.
  ${un.GetParameters} $0
  ClearErrors
  ${un.GetOptions} $0 "/SPIEL" $1
  ${IfNot} ${Errors}
    !insertmacro SelectSection ${UnSpiel}
  ${EndIf}
  ClearErrors
  ${un.GetOptions} $0 "/DATEN" $1
  ${IfNot} ${Errors}
    !insertmacro SelectSection ${UnDaten}
  ${EndIf}
FunctionEnd
