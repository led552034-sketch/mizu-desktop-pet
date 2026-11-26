﻿# =============================================================================
# 米孜桌寵 (Mizu Desktop Pet) - Windows 原生免安裝版 (PowerShell + WPF)
# 專為鏟屎官量身打造的溫柔可愛桌寵，無須安裝 Python 即可在 Windows 10/11 直接執行！
# =============================================================================

# 確保在 STA 單執行緒模式下執行 WPF
if ([System.Threading.Thread]::CurrentThread.GetApartmentState() -ne [System.Threading.ApartmentState]::STA) {
    $scriptPath = $MyInvocation.MyCommand.Path
    Start-Process powershell.exe -ArgumentList "-NoProfile -ExecutionPolicy Bypass -Sta -WindowStyle Hidden -File `"$scriptPath`""
    exit
}

Add-Type -AssemblyName PresentationFramework
Add-Type -AssemblyName PresentationCore
Add-Type -AssemblyName WindowsBase
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$spritesDir = Join-Path $scriptDir "assets\sprites"
$spritesLeftDir = Join-Path $scriptDir "assets\sprites_left"
$notesDir = Join-Path $scriptDir "assets\notes"
$memesDir = Join-Path $scriptDir "assets\memes"
$uiDir = Join-Path $scriptDir "assets\ui"
$soundsDir = Join-Path $scriptDir "assets\sounds"

# 取得主要螢幕解析度
$screenWidth = [System.Windows.SystemParameters]::PrimaryScreenWidth
$screenHeight = [System.Windows.SystemParameters]::PrimaryScreenHeight

# 筆刷轉換器 (確保跨 .NET 版本無色碼型別轉換錯誤)
$bc = New-Object System.Windows.Media.BrushConverter

# 音效播放器 (預設靜音)
$script:soundEnabled = $false
$soundPlayer = New-Object System.Media.SoundPlayer

function Play-PetSound($name) {
    if (-not $script:soundEnabled) { return }
    try {
        $wavPath = Join-Path $soundsDir "$name.wav"
        if (Test-Path $wavPath) {
            $soundPlayer.SoundLocation = $wavPath
            $soundPlayer.Play()
        }
    } catch {}
}

# -----------------------------------------------------------------------------
# 活動範圍計算 ("FULL", "BOTTOM_HALF", "NEAR_CUSHION")
# -----------------------------------------------------------------------------
$script:roamMode = "FULL"

function Get-RoamRect() {
    $margin = 60
    if ($script:roamMode -eq "BOTTOM_HALF") {
        $top = [int]($screenHeight * 0.52)
        $bottom = [int]($screenHeight - 210)
        return @{
            Left = $margin
            Top = $top
            Right = [int]($screenWidth - 250)
            Bottom = $bottom
            Width = [int]($screenWidth - 250 - $margin + 220)
            Height = [int]($bottom - $top + 170)
        }
    } elseif ($script:roamMode -eq "NEAR_CUSHION") {
        $cx = $cushionWindow.Left + 120
        $cy = $cushionWindow.Top + 80
        $radius = 450
        $l = [Math]::Max($margin, [int]($cx - $radius))
        $r = [Math]::Min([int]($screenWidth - 250), [int]($cx + $radius - 220))
        $t = [Math]::Max($margin, [int]($cy - $radius))
        $b = [Math]::Min([int]($screenHeight - 210), [int]($cy + $radius - 170))
        return @{
            Left = $l
            Top = $t
            Right = $r
            Bottom = $b
            Width = [int]($r - $l + 220)
            Height = [int]($b - $t + 170)
        }
    } else {
        return @{
            Left = $margin
            Top = $margin
            Right = [int]($screenWidth - 250)
            Bottom = [int]($screenHeight - 210)
            Width = [int]($screenWidth - 250 - $margin + 220)
            Height = [int]($screenHeight - 210 - $margin + 170)
        }
    }
}

# -----------------------------------------------------------------------------
# 活動邊界指示框 (Boundary Window) - 半透明粉色虛線框，滑鼠完全穿透
# -----------------------------------------------------------------------------
$boundaryWindow = New-Object System.Windows.Window
$boundaryWindow.WindowStyle = [System.Windows.WindowStyle]::None
$boundaryWindow.AllowsTransparency = $true
$boundaryWindow.Topmost = $true
$boundaryWindow.Background = [System.Windows.Media.Brushes]::Transparent
$boundaryWindow.ShowInTaskbar = $false
$boundaryWindow.IsHitTestVisible = $false
$boundaryWindow.Left = 0
$boundaryWindow.Top = 0
$boundaryWindow.Width = $screenWidth
$boundaryWindow.Height = $screenHeight

$boundaryCanvas = New-Object System.Windows.Controls.Canvas
$boundaryWindow.Content = $boundaryCanvas

$boundaryBorder = New-Object System.Windows.Controls.Border
$boundaryBorder.BorderBrush = $bc.ConvertFromString("#C8FF6987")
$boundaryBorder.BorderThickness = New-Object System.Windows.Thickness(2.5)
$boundaryBorder.CornerRadius = New-Object System.Windows.CornerRadius(16)
$boundaryBorder.Background = $bc.ConvertFromString("#19FFB6C1")

$pillBorder = New-Object System.Windows.Controls.Border
$pillBorder.Background = $bc.ConvertFromString("#E6FF6987")
$pillBorder.CornerRadius = New-Object System.Windows.CornerRadius(12)
$pillBorder.Padding = New-Object System.Windows.Thickness(12, 4, 12, 4)
$pillText = New-Object System.Windows.Controls.TextBlock
$pillText.Text = "🐾 米孜活動範圍：全螢幕漫遊"
$pillText.Foreground = [System.Windows.Media.Brushes]::White
$pillText.FontWeight = [System.Windows.FontWeights]::Bold
$pillText.FontSize = 12
$pillBorder.Child = $pillText

$boundaryCanvas.Children.Add($boundaryBorder) | Out-Null
$boundaryCanvas.Children.Add($pillBorder) | Out-Null

$script:boundaryPermanent = $false
$boundaryHideTimer = New-Object System.Windows.Threading.DispatcherTimer
$boundaryHideTimer.Interval = [TimeSpan]::FromSeconds(4)
$boundaryHideTimer.Add_Tick({
    if (-not $script:boundaryPermanent) {
        $boundaryWindow.Hide()
    }
    $boundaryHideTimer.Stop()
})

function Update-BoundaryDisplay($flash) {
    try {
        $rect = Get-RoamRect
        [System.Windows.Controls.Canvas]::SetLeft($boundaryBorder, $rect.Left)
        [System.Windows.Controls.Canvas]::SetTop($boundaryBorder, $rect.Top)
        $boundaryBorder.Width = $rect.Width
        $boundaryBorder.Height = $rect.Height

        [System.Windows.Controls.Canvas]::SetLeft($pillBorder, ($rect.Left + 16))
        [System.Windows.Controls.Canvas]::SetTop($pillBorder, ([Math]::Max(10, $rect.Top - 28)))
        
        $modeText = if ($script:roamMode -eq "BOTTOM_HALF") { "僅螢幕下半部 (工作不打擾)" } elseif ($script:roamMode -eq "NEAR_CUSHION") { "圍繞坐墊附近 (半徑450px)" } else { "全螢幕漫遊" }
        $pillText.Text = "🐾 米孜活動範圍：$modeText"

        if ($flash) {
            $boundaryWindow.Show()
            $boundaryHideTimer.Stop()
            $boundaryHideTimer.Start()
        } elseif ($script:boundaryPermanent) {
            $boundaryWindow.Show()
        }
    } catch {}
}

# -----------------------------------------------------------------------------
# 坐墊視窗 (Cushion Window) - 預設螢幕右下角、可拖曳、右鍵設定範圍
# -----------------------------------------------------------------------------
$cushionWindow = New-Object System.Windows.Window
$cushionWindow.Title = "MizuCushion"
$cushionWindow.WindowStyle = [System.Windows.WindowStyle]::None
$cushionWindow.AllowsTransparency = $true
$cushionWindow.Topmost = $true
$cushionWindow.Background = [System.Windows.Media.Brushes]::Transparent
$cushionWindow.ShowInTaskbar = $false
$cushionWindow.Width = 240
$cushionWindow.Height = 170
$cushionWindow.Left = [int]($screenWidth - 280)
$cushionWindow.Top = [int]($screenHeight - 210)
$cushionWindow.ToolTip = "米孜的專屬休息坐墊`n- 左鍵可自由拖曳調整位置`n- 右鍵可查看與設定米孜移動範圍`n- 雙擊坐墊呼喚米孜過來睡覺"

$cushionImage = New-Object System.Windows.Controls.Image
$cushionImgPath = Join-Path $uiDir "cushion.png"
if (Test-Path $cushionImgPath) {
    $b = New-Object System.Windows.Media.Imaging.BitmapImage
    $b.BeginInit()
    $b.UriSource = New-Object System.Uri($cushionImgPath)
    $b.EndInit()
    $cushionImage.Source = $b
    [System.Windows.Media.RenderOptions]::SetBitmapScalingMode($cushionImage, [System.Windows.Media.BitmapScalingMode]::NearestNeighbor)
}
$cushionWindow.Content = $cushionImage

# 坐墊拖曳與雙擊
$cushionWindow.Add_MouseLeftButtonDown({
    param($s, $e)
    if ($e.ClickCount -ge 2) {
        Call-MizuToCushion
    } else {
        try {
            $cushionWindow.DragMove()
            if ($script:state -eq "SLEEP" -or $script:state -eq "IDLE_LOAF") {
                $window.Left = [int]($cushionWindow.Left + 10)
                $window.Top = [int]($cushionWindow.Top - 60)
            }
            if ($script:roamMode -eq "NEAR_CUSHION") {
                Update-BoundaryDisplay $true
            }
        } catch {}
    }
})

# 坐墊右鍵選單
$cushionMenu = New-Object System.Windows.Controls.ContextMenu
$cMenuTitle = New-Object System.Windows.Controls.MenuItem
$cMenuTitle.Header = "🛋️ 米孜的專屬休息坐墊 (Cozy Cushion)"
$cMenuTitle.IsEnabled = $false
$cushionMenu.Items.Add($cMenuTitle) | Out-Null
$cushionMenu.Items.Add((New-Object System.Windows.Controls.Separator)) | Out-Null

$cMenuStatus = New-Object System.Windows.Controls.MenuItem
$cMenuStatus.Header = "📍 目前活動範圍：全螢幕漫遊"
$cMenuStatus.IsEnabled = $false
$cushionMenu.Items.Add($cMenuStatus) | Out-Null

$cMenuToggleBox = New-Object System.Windows.Controls.MenuItem
$cMenuToggleBox.Header = "👁️ 閃爍顯示移動範圍指示框"
$cMenuToggleBox.Add_Click({
    Update-BoundaryDisplay $true
})
$cushionMenu.Items.Add($cMenuToggleBox) | Out-Null
$cushionMenu.Items.Add((New-Object System.Windows.Controls.Separator)) | Out-Null

$cMenuFull = New-Object System.Windows.Controls.MenuItem
$cMenuFull.Header = "🌐 設定為：全螢幕漫遊 (可在整個桌面探索)"
$cMenuFull.Add_Click({
    $script:roamMode = "FULL"
    $cMenuStatus.Header = "📍 目前活動範圍：全螢幕漫遊"
    Update-BoundaryDisplay $true
})
$cushionMenu.Items.Add($cMenuFull) | Out-Null

$cMenuBottom = New-Object System.Windows.Controls.MenuItem
$cMenuBottom.Header = "📌 設定為：僅螢幕下半部活動 (工作看文件不遮擋)"
$cMenuBottom.Add_Click({
    $script:roamMode = "BOTTOM_HALF"
    $cMenuStatus.Header = "📍 目前活動範圍：僅螢幕下半部"
    Update-BoundaryDisplay $true
})
$cushionMenu.Items.Add($cMenuBottom) | Out-Null

$cMenuNear = New-Object System.Windows.Controls.MenuItem
$cMenuNear.Header = "🛋️ 設定為：圍繞坐墊附近活動 (半徑 450px)"
$cMenuNear.Add_Click({
    $script:roamMode = "NEAR_CUSHION"
    $cMenuStatus.Header = "📍 目前活動範圍：圍繞坐墊附近 450px"
    Update-BoundaryDisplay $true
})
$cushionMenu.Items.Add($cMenuNear) | Out-Null
$cushionMenu.Items.Add((New-Object System.Windows.Controls.Separator)) | Out-Null

$cMenuSleep = New-Object System.Windows.Controls.MenuItem
$cMenuSleep.Header = "😴 叫米孜回坐墊睡覺 (5分鐘暖心安睡)"
$cMenuSleep.Add_Click({
    Call-MizuToCushion
})
$cushionMenu.Items.Add($cMenuSleep) | Out-Null

$cMenuReset = New-Object System.Windows.Controls.MenuItem
$cMenuReset.Header = "🏠 將坐墊位置重置回螢幕右下角"
$cMenuReset.Add_Click({
    $cushionWindow.Left = [int]($screenWidth - 280)
    $cushionWindow.Top = [int]($screenHeight - 210)
    if ($script:state -eq "SLEEP" -or $script:state -eq "IDLE_LOAF") {
        $window.Left = [int]($cushionWindow.Left + 10)
        $window.Top = [int]($cushionWindow.Top - 60)
    }
    Update-BoundaryDisplay $true
})
$cushionMenu.Items.Add($cMenuReset) | Out-Null

$cushionWindow.ContextMenu = $cushionMenu

# -----------------------------------------------------------------------------
# 便條紙視窗管理
# -----------------------------------------------------------------------------
$activeNotes = New-Object System.Collections.ArrayList

function Show-StickyNote($imgPath, $startX, $startY) {
    $noteWin = New-Object System.Windows.Window
    $noteWin.WindowStyle = [System.Windows.WindowStyle]::None
    $noteWin.AllowsTransparency = $true
    $noteWin.Topmost = $true
    $noteWin.Background = [System.Windows.Media.Brushes]::Transparent
    $noteWin.ShowInTaskbar = $false
    $noteWin.Width = 290
    $noteWin.Height = 225
    $noteWin.Left = $startX
    $noteWin.Top = $startY

    $grid = New-Object System.Windows.Controls.Grid
    $noteWin.Content = $grid

    $img = New-Object System.Windows.Controls.Image
    $b = New-Object System.Windows.Media.Imaging.BitmapImage
    $b.BeginInit()
    $b.UriSource = New-Object System.Uri($imgPath)
    $b.EndInit()
    $img.Source = $b
    $grid.Children.Add($img) | Out-Null

    $closeBtn = New-Object System.Windows.Controls.Button
    $closeBtn.Content = "x"
    $closeBtn.Width = 26
    $closeBtn.Height = 26
    $closeBtn.HorizontalAlignment = [System.Windows.HorizontalAlignment]::Right
    $closeBtn.VerticalAlignment = [System.Windows.VerticalAlignment]::Top
    $closeBtn.Margin = New-Object System.Windows.Thickness(0, 8, 8, 0)
    $closeBtn.Background = [System.Windows.Media.Brushes]::Crimson
    $closeBtn.Foreground = [System.Windows.Media.Brushes]::White
    $closeBtn.FontWeight = [System.Windows.FontWeights]::Bold
    $closeBtn.Cursor = [System.Windows.Input.Cursors]::Hand
    $closeBtn.ToolTip = "點擊關閉此便條紙"
    $closeBtn.Add_Click({
        try {
            $activeNotes.Remove($noteWin)
            $noteWin.Close()
        } catch {}
    })
    $grid.Children.Add($closeBtn) | Out-Null

    $noteWin.Add_MouseLeftButtonDown({
        param($s, $e)
        try { $noteWin.DragMove() } catch {}
    })

    $noteWin.Add_MouseDoubleClick({
        try {
            $activeNotes.Remove($noteWin)
            $noteWin.Close()
        } catch {}
    })

    $noteWin.Add_MouseRightButtonDown({
        try {
            $activeNotes.Remove($noteWin)
            $noteWin.Close()
        } catch {}
    })

    $activeNotes.Add($noteWin) | Out-Null
    $noteWin.Show()
    Play-PetSound "paper"
}

# -----------------------------------------------------------------------------
# 主寵物視窗 (Mizu 米孜) - 固定 220x170 畫布
# -----------------------------------------------------------------------------
$window = New-Object System.Windows.Window
$window.Title = "MizuPet"
$window.WindowStyle = [System.Windows.WindowStyle]::None
$window.AllowsTransparency = $true
$window.Topmost = $true
$window.Background = [System.Windows.Media.Brushes]::Transparent
$window.ShowInTaskbar = $false
$window.Width = 220
$window.Height = 170
$window.Left = [int]($cushionWindow.Left + 10)
$window.Top = [int]($cushionWindow.Top - 60)

$mainGrid = New-Object System.Windows.Controls.Grid
$window.Content = $mainGrid

$petImage = New-Object System.Windows.Controls.Image
$petImage.Width = 220
$petImage.Height = 170
$mainGrid.Children.Add($petImage) | Out-Null
[System.Windows.Media.RenderOptions]::SetBitmapScalingMode($petImage, [System.Windows.Media.BitmapScalingMode]::NearestNeighbor)

# 本地愛心指示
$heartImage = New-Object System.Windows.Controls.Image
$heartImage.Width = 26
$heartImage.Height = 26
$heartPath = Join-Path $uiDir "heart.png"
if (Test-Path $heartPath) {
    $hb = New-Object System.Windows.Media.Imaging.BitmapImage
    $hb.BeginInit()
    $hb.UriSource = New-Object System.Uri($heartPath)
    $hb.EndInit()
    $heartImage.Source = $hb
}
$heartImage.HorizontalAlignment = [System.Windows.HorizontalAlignment]::Center
$heartImage.VerticalAlignment = [System.Windows.VerticalAlignment]::Top
$heartImage.Margin = New-Object System.Windows.Thickness(0, 24, 0, 0)
$heartImage.Visibility = [System.Windows.Visibility]::Hidden
$mainGrid.Children.Add($heartImage) | Out-Null

# 懸停右上角紅色關閉按鈕 [X]
$hoverCloseBtn = New-Object System.Windows.Controls.Button
$hoverCloseBtn.Content = "x"
$hoverCloseBtn.Width = 22
$hoverCloseBtn.Height = 22
$hoverCloseBtn.HorizontalAlignment = [System.Windows.HorizontalAlignment]::Right
$hoverCloseBtn.VerticalAlignment = [System.Windows.VerticalAlignment]::Top
$hoverCloseBtn.Margin = New-Object System.Windows.Thickness(0, 4, 4, 0)
$hoverCloseBtn.Background = [System.Windows.Media.Brushes]::Crimson
$hoverCloseBtn.Foreground = [System.Windows.Media.Brushes]::White
$hoverCloseBtn.FontWeight = [System.Windows.FontWeights]::Bold
$hoverCloseBtn.Cursor = [System.Windows.Input.Cursors]::Hand
$hoverCloseBtn.ToolTip = "完全退出程式"
$hoverCloseBtn.Visibility = [System.Windows.Visibility]::Hidden
$hoverCloseBtn.Add_Click({
    Quit-MizuPet
})
$mainGrid.Children.Add($hoverCloseBtn) | Out-Null

$window.Add_MouseEnter({ $hoverCloseBtn.Visibility = [System.Windows.Visibility]::Visible })
$window.Add_MouseLeave({ $hoverCloseBtn.Visibility = [System.Windows.Visibility]::Hidden })

# 狀態機變數
$state = "IDLE_STAND"
$facing = "RIGHT"
$frameIdx = 0
$stateTimer = 0
$targetX = [int]($screenWidth / 2 - 110)
$targetY = [int]($screenHeight - 230)
$speed = 3.2

# 5分鐘睡眠 = 300 秒 (50ms 一幀，共 6000 幀)
$SLEEP_TICKS = 6000

# 10分鐘便條紙冷卻
$lastNoteTime = [DateTime]::Now

# 本地愛心動畫計時
$heartTicks = 0
function Trigger-LocalHeart() {
    $script:heartTicks = 20
    $heartImage.Margin = New-Object System.Windows.Thickness(0, 24, 0, 0)
    $heartImage.Opacity = 1.0
    $heartImage.Visibility = [System.Windows.Visibility]::Visible
}

# 精靈圖快取
$cache = @{}
function Get-Sprite($name, $dir) {
    $folder = if ($dir -eq "RIGHT") { $spritesDir } else { $spritesLeftDir }
    $path = Join-Path $folder "$name.png"
    if (-not $cache.ContainsKey($path)) {
        if (Test-Path $path) {
            $b = New-Object System.Windows.Media.Imaging.BitmapImage
            $b.BeginInit()
            $b.UriSource = New-Object System.Uri($path)
            $b.EndInit()
            $cache[$path] = $b
        } else {
            return $null
        }
    }
    return $cache[$path]
}

$petImage.Source = Get-Sprite "sit_look" "RIGHT"

# 呼喚米孜走向坐墊並安睡5分鐘
function Call-MizuToCushion() {
    $script:targetX = [int]($cushionWindow.Left + 10)
    $script:targetY = [int]($cushionWindow.Top - 60)
    $script:state = "WALK_TO_CUSHION"
    $script:stateTimer = 0
    Play-PetSound "meow"
    Trigger-LocalHeart
}

# 狀態選擇函式
function Pick-NextState() {
    $script:frameIdx = 0
    $script:stateTimer = 0

    $now = [DateTime]::Now
    if (($now - $script:lastNoteTime).TotalMinutes -ge 10 -and $activeNotes.Count -eq 0) {
        $script:lastNoteTime = $now
        $notes = Get-ChildItem -Path $notesDir -Filter "*.png"
        if ($notes.Count -gt 0) {
            $chosenNote = $notes | Get-Random
            Show-StickyNote $chosenNote.FullName ($window.Left + 80) ($window.Top - 120)
        }
        $script:state = "GROOM"
        Trigger-LocalHeart
        return
    }

    $r = Get-Random -Minimum 0 -Maximum 100
    if ($r -lt 55) {
        $script:state = "WALK"
        $rect = Get-RoamRect
        $minX = $rect.Left
        $maxX = $rect.Right
        $minY = $rect.Top
        $maxY = $rect.Bottom

        $rWalk = Get-Random -Minimum 0 -Maximum 100
        if ($rWalk -lt 30) {
            $script:targetX = [Math]::Max($minX, [Math]::Min($maxX, [int]($window.Left + (Get-Random -Minimum -80 -Maximum 80))))
            $script:targetY = Get-Random -Minimum $minY -Maximum ([Math]::Max($minY + 20, [int]($window.Top - 140)))
        } elseif ($rWalk -lt 60) {
            $script:targetX = [Math]::Max($minX, [Math]::Min($maxX, [int]($window.Left + (Get-Random -Minimum -80 -Maximum 80))))
            $script:targetY = Get-Random -Minimum ([Math]::Min($maxY - 20, [int]($window.Top + 140))) -Maximum $maxY
        } else {
            $script:targetX = Get-Random -Minimum $minX -Maximum $maxX
            $script:targetY = Get-Random -Minimum $minY -Maximum $maxY
        }
    } elseif ($r -lt 70) {
        $script:state = "IDLE_STAND"
    } elseif ($r -lt 82) {
        $script:state = "GROOM"
        Play-PetSound "purr"
    } elseif ($r -lt 92) {
        Call-MizuToCushion
    } else {
        $script:state = "STRETCH"
        Play-PetSound "meow"
    }
}

# 遊戲主迴圈計時器 (20 FPS)
$gameTimer = New-Object System.Windows.Threading.DispatcherTimer
$gameTimer.Interval = [TimeSpan]::FromMilliseconds(50)

$gameTimer.Add_Tick({
    $script:frameIdx++
    $script:stateTimer++

    if ($script:heartTicks -gt 0) {
        $script:heartTicks--
        $topMargin = [Math]::Max(5, 24 - (20 - $script:heartTicks))
        $heartImage.Margin = New-Object System.Windows.Thickness(0, $topMargin, 0, 0)
        $heartImage.Opacity = [Math]::Max(0.0, $script:heartTicks / 20.0)
        if ($script:heartTicks -eq 0) {
            $heartImage.Visibility = [System.Windows.Visibility]::Hidden
        }
    }

    if ($script:state -eq "WALK") {
        $dx = $script:targetX - $window.Left
        $dy = $script:targetY - $window.Top
        $dist = [Math]::Sqrt($dx * $dx + $dy * $dy)

        if ($dist -lt 10 -or $script:stateTimer -gt 150) {
            Pick-NextState
            return
        }

        $window.Left += ($dx / $dist) * $script:speed
        $window.Top += ($dy / $dist) * $script:speed

        $absDx = [Math]::Abs($dx)
        $absDy = [Math]::Abs($dy)

        if ($absDy -gt 1.2 * $absDx -and $absDy -gt 12) {
            if ($dy -lt 0) {
                $waddleFacing = if ([int]($script:frameIdx / 4) % 2 -eq 0) { "RIGHT" } else { "LEFT" }
                $petImage.Source = Get-Sprite "butt_view" $waddleFacing
            } else {
                $stepFrame = if ([int]($script:frameIdx / 4) % 2 -eq 0) { "sit_front" } else { "sit_look" }
                $waddleFacing = if ([int]($script:frameIdx / 4) % 4 -lt 2) { "RIGHT" } else { "LEFT" }
                $petImage.Source = Get-Sprite $stepFrame $waddleFacing
            }
        } else {
            $script:facing = if ($dx -ge 0) { "RIGHT" } else { "LEFT" }
            $walkFrame = ($script:frameIdx % 6) + 1
            $petImage.Source = Get-Sprite "walk_$walkFrame" $script:facing
        }

        if ($script:frameIdx % 10 -eq 0) {
            Play-PetSound "patter"
        }
    }
    elseif ($script:state -eq "WALK_TO_CUSHION") {
        $destX = [int]($cushionWindow.Left + 10)
        $destY = [int]($cushionWindow.Top - 60)
        $dx = $destX - $window.Left
        $dy = $destY - $window.Top
        $dist = [Math]::Sqrt($dx * $dx + $dy * $dy)

        if ($dist -lt 12 -or $script:stateTimer -gt 350) {
            $window.Left = $destX
            $window.Top = $destY
            $script:state = "SLEEP"
            $script:stateTimer = 0
            Play-PetSound "purr"
            Trigger-LocalHeart
            return
        }

        $window.Left += ($dx / $dist) * ($script:speed * 1.2)
        $window.Top += ($dy / $dist) * ($script:speed * 1.2)

        $absDx = [Math]::Abs($dx)
        $absDy = [Math]::Abs($dy)
        if ($absDy -gt 1.2 * $absDx -and $absDy -gt 12) {
            if ($dy -lt 0) {
                $waddleFacing = if ([int]($script:frameIdx / 4) % 2 -eq 0) { "RIGHT" } else { "LEFT" }
                $petImage.Source = Get-Sprite "butt_view" $waddleFacing
            } else {
                $stepFrame = if ([int]($script:frameIdx / 4) % 2 -eq 0) { "sit_front" } else { "sit_look" }
                $waddleFacing = if ([int]($script:frameIdx / 4) % 4 -lt 2) { "RIGHT" } else { "LEFT" }
                $petImage.Source = Get-Sprite $stepFrame $waddleFacing
            }
        } else {
            $script:facing = if ($dx -ge 0) { "RIGHT" } else { "LEFT" }
            $walkFrame = ($script:frameIdx % 6) + 1
            $petImage.Source = Get-Sprite "walk_$walkFrame" $script:facing
        }
    }
    elseif ($script:state -eq "SLEEP") {
        $petImage.Source = Get-Sprite "sleep" $script:facing
        if ($script:stateTimer -gt $SLEEP_TICKS) {
            $script:state = "STRETCH"
            $script:stateTimer = 0
            Play-PetSound "meow"
            Trigger-LocalHeart
        }
    }
    elseif ($script:state -eq "IDLE_STAND") {
        $wFrame = if ([int]($script:frameIdx / 5) % 2 -eq 0) { "idle_stand_1" } else { "idle_stand_2" }
        $petImage.Source = Get-Sprite $wFrame $script:facing
        if ($script:stateTimer -gt 60) { Pick-NextState }
    }
    elseif ($script:state -eq "GROOM") {
        $gFrame = if ([int]($script:frameIdx / 4) % 2 -eq 0) { "groom_1" } else { "groom_2" }
        $petImage.Source = Get-Sprite $gFrame $script:facing
        if ($script:stateTimer -gt 60) { Pick-NextState }
    }
    elseif ($script:state -eq "STRETCH") {
        $petImage.Source = Get-Sprite "stretch" $script:facing
        if ($script:stateTimer -gt 35) { Pick-NextState }
    }
    elseif ($script:state -eq "BUTT_VIEW") {
        $petImage.Source = Get-Sprite "butt_view" "RIGHT"
        if ($script:stateTimer -gt 40) { Pick-NextState }
    }
})

# 點擊寵物：若在睡覺則輕柔喚醒；平時摸摸撒嬌
$window.Add_MouseLeftButtonDown({
    param($s, $e)
    if ($script:state -eq "SLEEP") {
        $script:state = "STRETCH"
        $script:stateTimer = 0
        Play-PetSound "meow"
        Trigger-LocalHeart
    } else {
        Play-PetSound "purr"
        Play-PetSound "meow"
        $script:state = "GROOM"
        $script:stateTimer = 0
        Trigger-LocalHeart
    }
    try { $window.DragMove() } catch {}
})

# 寵物右鍵選單
$contextMenu = New-Object System.Windows.Controls.ContextMenu

$itemTitle = New-Object System.Windows.Controls.MenuItem
$itemTitle.Header = "🐾 鏟屎官的專屬米孜 (Mizu Desktop Pet)"
$itemTitle.IsEnabled = $false
$contextMenu.Items.Add($itemTitle) | Out-Null
$contextMenu.Items.Add((New-Object System.Windows.Controls.Separator)) | Out-Null

$itemPet = New-Object System.Windows.Controls.MenuItem
$itemPet.Header = "💕 摸摸米孜 (米孜蹭蹭鏟屎官的手)"
$itemPet.Add_Click({
    Play-PetSound "purr"
    Play-PetSound "meow"
    $script:state = "GROOM"
    $script:stateTimer = 0
    Trigger-LocalHeart
})
$contextMenu.Items.Add($itemPet) | Out-Null

$itemNote = New-Object System.Windows.Controls.MenuItem
$itemNote.Header = "💌 送愛心小紙條給鏟屎官"
$itemNote.Add_Click({
    $notes = Get-ChildItem -Path $notesDir -Filter "*.png"
    if ($notes.Count -gt 0) {
        $n = $notes | Get-Random
        Show-StickyNote $n.FullName ($window.Left + 60) ($window.Top - 130)
        Trigger-LocalHeart
    }
})
$contextMenu.Items.Add($itemNote) | Out-Null

$itemSleep = New-Object System.Windows.Controls.MenuItem
$itemSleep.Header = "🛋️ 回坐墊睡覺 (5分鐘暖心安睡)"
$itemSleep.Add_Click({
    Call-MizuToCushion
})
$contextMenu.Items.Add($itemSleep) | Out-Null

$itemStretch = New-Object System.Windows.Controls.MenuItem
$itemStretch.Header = "🙆 伸大懶腰，為鏟屎官打氣！"
$itemStretch.Add_Click({
    $script:state = "STRETCH"
    $script:stateTimer = 0
    Play-PetSound "meow"
})
$contextMenu.Items.Add($itemStretch) | Out-Null

$itemButt = New-Object System.Windows.Controls.MenuItem
$itemButt.Header = "🍑 秀出可愛屁屁療癒鏟屎官"
$itemButt.Add_Click({
    $script:state = "BUTT_VIEW"
    $script:stateTimer = 0
})
$contextMenu.Items.Add($itemButt) | Out-Null

$contextMenu.Items.Add((New-Object System.Windows.Controls.Separator)) | Out-Null

$itemSound = New-Object System.Windows.Controls.MenuItem
$itemSound.Header = "🔇 聲音開關 (目前：已靜音)"
$itemSound.IsCheckable = $true
$itemSound.IsChecked = $script:soundEnabled
$itemSound.Add_Click({
    $script:soundEnabled = -not $script:soundEnabled
    $itemSound.IsChecked = $script:soundEnabled
    if ($script:soundEnabled) {
        $itemSound.Header = "🔊 聲音開關 (目前：已開啟)"
        Play-PetSound "purr"
    } else {
        $itemSound.Header = "🔇 聲音開關 (目前：已靜音)"
    }
})
$contextMenu.Items.Add($itemSound) | Out-Null

$itemClear = New-Object System.Windows.Controls.MenuItem
$itemClear.Header = "🧹 收起畫面上所有便條紙"
$itemClear.Add_Click({
    foreach ($n in $activeNotes) {
        try { $n.Close() } catch {}
    }
    $activeNotes.Clear()
})
$contextMenu.Items.Add($itemClear) | Out-Null

$contextMenu.Items.Add((New-Object System.Windows.Controls.Separator)) | Out-Null

# 完全退出函式
function Quit-MizuPet() {
    try { $gameTimer.Stop() } catch {}
    try { $boundaryHideTimer.Stop() } catch {}
    try { $cushionWindow.Close() } catch {}
    try { $boundaryWindow.Close() } catch {}
    foreach ($n in $activeNotes) { try { $n.Close() } catch {} }
    try { $window.Close() } catch {}
    [System.Environment]::Exit(0)
}

$itemExit = New-Object System.Windows.Controls.MenuItem
$itemExit.Header = "❌ 完全退出程式 (Exit Mizu)"
$itemExit.Foreground = [System.Windows.Media.Brushes]::Crimson
$itemExit.Add_Click({
    Quit-MizuPet
})
$contextMenu.Items.Add($itemExit) | Out-Null

$window.ContextMenu = $contextMenu

# ESC 鍵退出
$window.Add_KeyDown({
    param($s, $e)
    if ($e.Key -eq [System.Windows.Input.Key]::Escape) {
        Quit-MizuPet
    }
})

# 顯示視窗並啟動 WPF 事件迴圈
$cushionWindow.Show()
$window.Owner = $cushionWindow
$window.Show()
$gameTimer.Start()
Trigger-LocalHeart

[System.Windows.Threading.Dispatcher]::Run()
