' Launch the companion hidden at login (no console window)
Dim bat
bat = "C:\dev\work\KiCadTeamLibrariesClient\start.bat"   ' <-- ABSOLUTE PATH
CreateObject("Wscript.Shell").Run """" & bat & """", 0, False