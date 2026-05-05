Option Explicit

Const DEFAULT_CONNECTION_INDEX = -1
Const DEFAULT_SESSION_INDEX = -1
Const DEFAULT_MAX_SAMPLE_ROWS = 5
Const DEFAULT_MAX_SAMPLE_COLUMNS = 8

Dim gFso
Set gFso = CreateObject("Scripting.FileSystemObject")

Dim gOutFile
Dim gConnIndex
Dim gSessIndex
Dim gMaxSampleRows
Dim gMaxSampleColumns
Dim gOutputPath

gConnIndex = ParseIndexArg("conn", DEFAULT_CONNECTION_INDEX)
gSessIndex = ParseIndexArg("sess", DEFAULT_SESSION_INDEX)
gMaxSampleRows = ParsePositiveArg("rows", DEFAULT_MAX_SAMPLE_ROWS)
gMaxSampleColumns = ParsePositiveArg("cols", DEFAULT_MAX_SAMPLE_COLUMNS)
gOutputPath = ParseStringArg("out", BuildDefaultOutputPath())

If HasFlag("help") Or HasFlag("/?") Or HasFlag("?") Then
    PrintUsage
    WScript.Quit 0
End If

Dim outFolder
outFolder = gFso.GetParentFolderName(gOutputPath)
If outFolder <> "" And Not gFso.FolderExists(outFolder) Then
    gFso.CreateFolder outFolder
End If

Set gOutFile = gFso.CreateTextFile(gOutputPath, True)

On Error Resume Next
RunInspection
If Err.Number <> 0 Then
    LogLine "ERROR: " & Err.Description & " (0x" & Hex(Err.Number) & ")"
    WScript.Echo "Inspection failed. See: " & gOutputPath
    gOutFile.Close
    WScript.Quit 1
End If
On Error GoTo 0

gOutFile.Close
WScript.Echo "DB02 inspection written to: " & gOutputPath

Sub RunInspection()
    Dim sapGui, app, sess
    Dim transactionCode, activeWindowTitle

    Set sapGui = GetObject("SAPGUI")
    Set app = sapGui.GetScriptingEngine
    Set sess = ResolveSession(app)

    If sess Is Nothing Then
        Err.Raise 513, , "Could not find an open SAP session to inspect."
    End If

    transactionCode = SafeRead(sess, "Info.Transaction", "")
    activeWindowTitle = SafeRead(sess, "ActiveWindow.Text", "")

    LogLine "SAP DB02 screen inspection"
    LogLine "Timestamp: " & Now
    LogLine "Connection index: " & gConnIndex
    LogLine "Session index: " & gSessIndex
    LogLine "Transaction: " & transactionCode
    LogLine "Active window title: " & activeWindowTitle
    LogLine "User: " & SafeRead(sess, "Info.User", "")
    LogLine "System: " & SafeRead(sess, "Info.SystemName", "")
    LogLine "Client: " & SafeRead(sess, "Info.Client", "")
    LogLine "Output file: " & gOutputPath
    LogLine String(72, "=")

    DumpWindowSummary sess
    LogLine String(72, "=")
    DumpKnownRoots sess
End Sub

Sub DumpWindowSummary(sess)
    Dim wnd0, usr

    LogLine "Window summary"
    Set wnd0 = sess.findById("wnd[0]")
    LogLine "wnd[0] type: " & SafeRead(wnd0, "Type", "")
    LogLine "wnd[0] text: " & SafeRead(wnd0, "Text", "")

    On Error Resume Next
    Set usr = sess.findById("wnd[0]/usr")
    If Err.Number <> 0 Then
        Err.Clear
        LogLine "wnd[0]/usr: not found"
        On Error GoTo 0
        Exit Sub
    End If
    On Error GoTo 0

    LogLine "wnd[0]/usr type: " & SafeRead(usr, "Type", "")
    LogLine "wnd[0]/usr child count: " & SafeRead(usr, "Children.Count", "")
End Sub

Sub DumpKnownRoots(sess)
    DumpRootById sess, "wnd[0]"
    DumpRootById sess, "wnd[0]/usr"
    DumpRootById sess, "wnd[1]"
    DumpRootById sess, "wnd[1]/usr"
End Sub

Sub DumpRootById(sess, elementId)
    Dim root

    On Error Resume Next
    Set root = sess.findById(elementId)
    If Err.Number <> 0 Then
        Err.Clear
        On Error GoTo 0
        Exit Sub
    End If
    On Error GoTo 0

    LogLine "Window dump: " & elementId
    DumpChildren root, 0
    LogLine String(72, "-")
End Sub

Sub DumpChildren(obj, level)
    Dim i, child, childCount

    LogElement obj, level

    childCount = GetChildCount(obj)
    If childCount <= 0 Then
        Exit Sub
    End If

    For i = 0 To childCount - 1
        Set child = GetChildByIndex(obj, i)

        If Not child Is Nothing Then
            DumpChildren child, level + 1
        End If
    Next
End Sub

Sub LogElement(obj, level)
    Dim pad, header, details
    pad = String(level * 2, " ")

    header = pad & SafeRead(obj, "Id", "<no-id>") & _
        " | " & SafeRead(obj, "Type", "<no-type>")

    If SafeRead(obj, "SubType", "") <> "" Then
        header = header & " | " & SafeRead(obj, "SubType", "")
    End If

    LogLine header

    details = BuildDetailLine(obj, pad & "  ")
    If details <> "" Then
        LogLine details
    End If

    LogGridSample obj, pad & "  "
End Sub

Function BuildDetailLine(obj, prefix)
    Dim parts
    parts = ""

    parts = AppendKeyValue(parts, "Name", SafeRead(obj, "Name", ""))
    parts = AppendKeyValue(parts, "Text", SafeRead(obj, "Text", ""))
    parts = AppendKeyValue(parts, "Tooltip", SafeRead(obj, "Tooltip", ""))
    parts = AppendKeyValue(parts, "DefaultTooltip", SafeRead(obj, "DefaultTooltip", ""))
    parts = AppendKeyValue(parts, "Title", SafeRead(obj, "Title", ""))
    parts = AppendKeyValue(parts, "IconName", SafeRead(obj, "IconName", ""))
    parts = AppendKeyValue(parts, "ShellType", SafeRead(obj, "ShellType", ""))
    parts = AppendKeyValue(parts, "RowCount", SafeRead(obj, "RowCount", ""))
    parts = AppendKeyValue(parts, "ColumnCount", SafeRead(obj, "ColumnCount", ""))
    parts = AppendKeyValue(parts, "VisibleRowCount", SafeRead(obj, "VisibleRowCount", ""))
    parts = AppendKeyValue(parts, "SelectedRows", SafeRead(obj, "SelectedRows", ""))
    parts = AppendKeyValue(parts, "SelectedColumns", SafeRead(obj, "SelectedColumns", ""))
    parts = AppendKeyValue(parts, "CurrentCellRow", SafeRead(obj, "CurrentCellRow", ""))
    parts = AppendKeyValue(parts, "CurrentCellColumn", SafeRead(obj, "CurrentCellColumn", ""))
    parts = AppendKeyValue(parts, "ColumnOrder", JoinVariant(SafeReadVariant(obj, "ColumnOrder")))

    If parts = "" Then
        BuildDetailLine = ""
    Else
        BuildDetailLine = prefix & parts
    End If
End Function

Sub LogGridSample(obj, prefix)
    Dim rowCount, columns, rowLimit, rowIndex, line

    rowCount = ToLong(SafeRead(obj, "RowCount", -1))
    columns = NormalizeListVariant(SafeReadVariant(obj, "ColumnOrder"), gMaxSampleColumns)

    If rowCount < 0 And IsEmpty(columns) Then
        Exit Sub
    End If

    If IsEmpty(columns) Then
        columns = BuildFallbackColumns(obj)
    End If

    If IsEmpty(columns) Then
        LogLine prefix & "Grid-like control detected, but column metadata is not exposed."
        Exit Sub
    End If

    rowLimit = rowCount
    If rowLimit < 0 Or rowLimit > gMaxSampleRows Then
        rowLimit = gMaxSampleRows
    End If

    LogLine prefix & "Sample columns: " & JoinVariant(columns)

    If rowLimit <= 0 Then
        Exit Sub
    End If

    For rowIndex = 0 To rowLimit - 1
        line = ReadGridRow(obj, columns, rowIndex)
        If line <> "" Then
            LogLine prefix & "Row " & rowIndex & ": " & line
        End If
    Next
End Sub

Function BuildFallbackColumns(obj)
    Dim count, i, values()

    count = ToLong(SafeRead(obj, "ColumnCount", 0))
    If count <= 0 Then
        BuildFallbackColumns = Empty
        Exit Function
    End If

    If count > gMaxSampleColumns Then
        count = gMaxSampleColumns
    End If

    ReDim values(count - 1)
    For i = 0 To count - 1
        values(i) = CStr(i)
    Next

    BuildFallbackColumns = values
End Function

Function ReadGridRow(obj, columns, rowIndex)
    Dim pieces, i, colId, cellValue
    pieces = ""

    For i = 0 To UBound(columns)
        If i >= gMaxSampleColumns Then
            Exit For
        End If

        colId = CStr(columns(i))
        cellValue = SafeGetCellValue(obj, rowIndex, colId)
        If cellValue <> "" Then
            pieces = AppendKeyValue(pieces, colId, cellValue)
        End If
    Next

    ReadGridRow = pieces
End Function

Function SafeGetCellValue(obj, rowIndex, colId)
    On Error Resume Next
    SafeGetCellValue = ""
    SafeGetCellValue = obj.GetCellValue(rowIndex, colId)
    If Err.Number <> 0 Then
        Err.Clear
        SafeGetCellValue = ""
    End If
    On Error GoTo 0
End Function

Function SafeRead(obj, path, defaultValue)
    On Error Resume Next
    Select Case LCase(path)
        Case "id"
            SafeRead = CleanValue(obj.Id)
        Case "type"
            SafeRead = CleanValue(obj.Type)
        Case "subtype"
            SafeRead = CleanValue(obj.SubType)
        Case "name"
            SafeRead = CleanValue(obj.Name)
        Case "text"
            SafeRead = CleanValue(obj.Text)
        Case "tooltip"
            SafeRead = CleanValue(obj.Tooltip)
        Case "defaulttooltip"
            SafeRead = CleanValue(obj.DefaultTooltip)
        Case "title"
            SafeRead = CleanValue(obj.Title)
        Case "iconname"
            SafeRead = CleanValue(obj.IconName)
        Case "shelltype"
            SafeRead = CleanValue(obj.ShellType)
        Case "rowcount"
            SafeRead = CleanValue(obj.RowCount)
        Case "columncount"
            SafeRead = CleanValue(obj.ColumnCount)
        Case "visiblerowcount"
            SafeRead = CleanValue(obj.VisibleRowCount)
        Case "selectedrows"
            SafeRead = CleanValue(obj.SelectedRows)
        Case "selectedcolumns"
            SafeRead = CleanValue(obj.SelectedColumns)
        Case "currentcellrow"
            SafeRead = CleanValue(obj.CurrentCellRow)
        Case "currentcellcolumn"
            SafeRead = CleanValue(obj.CurrentCellColumn)
        Case "children.count"
            SafeRead = CleanValue(obj.Children.Count)
        Case "info.transaction"
            SafeRead = CleanValue(obj.Info.Transaction)
        Case "info.user"
            SafeRead = CleanValue(obj.Info.User)
        Case "info.systemname"
            SafeRead = CleanValue(obj.Info.SystemName)
        Case "info.client"
            SafeRead = CleanValue(obj.Info.Client)
        Case "activewindow.text"
            SafeRead = CleanValue(obj.ActiveWindow.Text)
        Case Else
            SafeRead = defaultValue
    End Select

    If Err.Number <> 0 Then
        Err.Clear
        SafeRead = defaultValue
    End If
    On Error GoTo 0
End Function

Function SafeReadVariant(obj, propName)
    On Error Resume Next

    Select Case LCase(propName)
        Case "columnorder"
            SafeReadVariant = obj.ColumnOrder
        Case Else
            SafeReadVariant = Empty
    End Select

    If Err.Number <> 0 Then
        Err.Clear
        SafeReadVariant = Empty
    End If
    On Error GoTo 0
End Function

Function ResolveSession(app)
    Dim conn, sess, connIndex, sessIndex, transactionCode
    Dim fallbackSession

    Set fallbackSession = Nothing

    If gConnIndex >= 0 And gSessIndex >= 0 Then
        Set conn = GetChildByIndex(app, gConnIndex)
        If Not conn Is Nothing Then
            Set sess = GetChildByIndex(conn, gSessIndex)
            If Not sess Is Nothing Then
                Set ResolveSession = sess
                Exit Function
            End If
        End If
    End If

    For connIndex = 0 To GetChildCount(app) - 1
        Set conn = GetChildByIndex(app, connIndex)
        If Not conn Is Nothing Then
            For sessIndex = 0 To GetChildCount(conn) - 1
                Set sess = GetChildByIndex(conn, sessIndex)
                If Not sess Is Nothing Then
                    transactionCode = UCase(CStr(SafeRead(sess, "Info.Transaction", "")))
                    If transactionCode = "DB02" Then
                        gConnIndex = connIndex
                        gSessIndex = sessIndex
                        Set ResolveSession = sess
                        Exit Function
                    End If

                    If fallbackSession Is Nothing Then
                        Set fallbackSession = sess
                        gConnIndex = connIndex
                        gSessIndex = sessIndex
                    End If
                End If
            Next
        End If
    Next

    If Not fallbackSession Is Nothing Then
        Set ResolveSession = fallbackSession
    Else
        Set ResolveSession = Nothing
    End If
End Function

Function GetChildCount(obj)
    Dim count
    count = ToLong(SafeRead(obj, "Children.Count", 0))
    If count < 0 Then
        count = 0
    End If
    GetChildCount = count
End Function

Function GetChildByIndex(obj, index)
    Dim child
    Set child = Nothing

    On Error Resume Next
    Set child = obj.Children(CLng(index))
    If Err.Number <> 0 Then
        Err.Clear
        Set child = Nothing
    End If

    If child Is Nothing Then
        Set child = TryChildrenItem(obj, CLng(index))
    End If
    If child Is Nothing Then
        Set child = TryChildrenDirect(obj, CStr(index))
    End If
    If child Is Nothing Then
        Set child = TryChildrenItem(obj, CStr(index))
    End If
    On Error GoTo 0

    Set GetChildByIndex = child
End Function

Function TryChildrenDirect(obj, index)
    Set TryChildrenDirect = Nothing
    On Error Resume Next
    Set TryChildrenDirect = obj.Children(index)
    If Err.Number <> 0 Then
        Err.Clear
        Set TryChildrenDirect = Nothing
    End If
    On Error GoTo 0
End Function

Function TryChildrenItem(obj, index)
    Set TryChildrenItem = Nothing
    On Error Resume Next
    Set TryChildrenItem = obj.Children.Item(index)
    If Err.Number <> 0 Then
        Err.Clear
        Set TryChildrenItem = Nothing
    End If
    On Error GoTo 0
End Function

Function CleanValue(value)
    If IsObject(value) Then
        CleanValue = "<object>"
        Exit Function
    End If

    If IsArray(value) Then
        CleanValue = JoinVariant(value)
        Exit Function
    End If

    CleanValue = Trim(Replace(Replace(CStr(value), vbCr, " "), vbLf, " "))
End Function

Function JoinVariant(value)
    Dim output, item

    output = ""

    If IsEmpty(value) Then
        JoinVariant = ""
        Exit Function
    End If

    If IsArray(value) Then
        For Each item In value
            If output <> "" Then
                output = output & ", "
            End If
            output = output & CleanValue(item)
        Next
        JoinVariant = output
        Exit Function
    End If

    If IsObject(value) Then
        On Error Resume Next
        For Each item In value
            If output <> "" Then
                output = output & ", "
            End If
            output = output & CleanValue(item)
        Next
        If Err.Number = 0 And output <> "" Then
            JoinVariant = output
            On Error GoTo 0
            Exit Function
        End If
        Err.Clear
        On Error GoTo 0
    End If

    JoinVariant = CleanValue(value)
End Function

Function NormalizeListVariant(value, maxItems)
    Dim result(), count, item

    If IsEmpty(value) Then
        NormalizeListVariant = Empty
        Exit Function
    End If

    count = -1

    If IsArray(value) Then
        For Each item In value
            count = count + 1
            ReDim Preserve result(count)
            result(count) = CleanValue(item)
            If count + 1 >= maxItems Then
                Exit For
            End If
        Next
    ElseIf IsObject(value) Then
        On Error Resume Next
        For Each item In value
            count = count + 1
            ReDim Preserve result(count)
            result(count) = CleanValue(item)
            If count + 1 >= maxItems Then
                Exit For
            End If
        Next
        If Err.Number <> 0 Then
            Err.Clear
            NormalizeListVariant = Empty
            On Error GoTo 0
            Exit Function
        End If
        On Error GoTo 0
    Else
        ReDim result(0)
        result(0) = CleanValue(value)
        count = 0
    End If

    If count < 0 Then
        NormalizeListVariant = Empty
    Else
        NormalizeListVariant = result
    End If
End Function

Function AppendKeyValue(existing, key, value)
    If Trim(CStr(value)) = "" Then
        AppendKeyValue = existing
        Exit Function
    End If

    If existing <> "" Then
        existing = existing & " | "
    End If

    AppendKeyValue = existing & key & "=" & value
End Function

Function ToLong(value)
    On Error Resume Next
    ToLong = CLng(value)
    If Err.Number <> 0 Then
        Err.Clear
        ToLong = -1
    End If
    On Error GoTo 0
End Function

Function ParseIndexArg(name, defaultValue)
    Dim rawValue, parsedValue
    rawValue = ParseStringArg(name, "")
    If rawValue = "" Then
        ParseIndexArg = defaultValue
        Exit Function
    End If

    On Error Resume Next
    parsedValue = CLng(rawValue)
    If Err.Number <> 0 Then
        Err.Clear
        ParseIndexArg = defaultValue
    Else
        ParseIndexArg = parsedValue
    End If
    On Error GoTo 0
End Function

Function ParsePositiveArg(name, defaultValue)
    Dim value
    value = ParseIndexArg(name, defaultValue)
    If value <= 0 Then
        ParsePositiveArg = defaultValue
    Else
        ParsePositiveArg = value
    End If
End Function

Function ParseStringArg(name, defaultValue)
    Dim i, arg, prefix
    prefix = LCase(name) & "="

    For i = 0 To WScript.Arguments.Count - 1
        arg = WScript.Arguments(i)
        If LCase(Left(arg, Len(prefix))) = prefix Then
            ParseStringArg = Mid(arg, Len(prefix) + 1)
            Exit Function
        End If
    Next

    ParseStringArg = defaultValue
End Function

Function HasFlag(name)
    Dim i, arg
    For i = 0 To WScript.Arguments.Count - 1
        arg = LCase(WScript.Arguments(i))
        If arg = LCase(name) Or arg = "--" & LCase(name) Then
            HasFlag = True
            Exit Function
        End If
    Next
    HasFlag = False
End Function

Function BuildDefaultOutputPath()
    Dim shell, tempFolder
    Set shell = CreateObject("WScript.Shell")
    tempFolder = shell.ExpandEnvironmentStrings("%TEMP%")
    BuildDefaultOutputPath = tempFolder & "\db02_screen_inspection.txt"
End Function

Sub LogLine(text)
    gOutFile.WriteLine text
End Sub

Sub PrintUsage()
    WScript.Echo "Usage:"
    WScript.Echo "  cscript //nologo tools\db02_screen_inspector.vbs"
    WScript.Echo "  cscript //nologo tools\db02_screen_inspector.vbs out=C:\Temp\db02_dump.txt"
    WScript.Echo "  cscript //nologo tools\db02_screen_inspector.vbs conn=0 sess=0 rows=8 cols=10"
    WScript.Echo ""
    WScript.Echo "Arguments:"
    WScript.Echo "  conn=<n>   SAP connection index, default auto-detect"
    WScript.Echo "  sess=<n>   SAP session index, default auto-detect"
    WScript.Echo "  rows=<n>   sample rows to read from grid-like controls, default 5"
    WScript.Echo "  cols=<n>   sample columns to read from grid-like controls, default 8"
    WScript.Echo "  out=<path> output file path, default %TEMP%\db02_screen_inspection.txt"
End Sub
