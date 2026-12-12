(() => {
  "use strict";

  const POLL_INTERVAL_MS = 1400;
  const RETRY_INTERVAL_MS = 3000;
  const BEAT_SHIFT_SECONDS = 0.05;

  const copy = {
    "zh-CN": {
      brand: "声轨工坊", localOnly: "文件仅在本机处理", uiLanguage: "界面语言", eyebrow: "本地一键处理",
      headline: "把一首歌，变成可继续编辑的演唱工程", lead: "导入歌曲和歌词，选择目标软件。人声分离、旋律识别、歌词对齐与格式转换会自动完成。",
      newTask: "新任务", prepareSong: "准备歌曲", songFile: "歌曲文件", required: "必选", chooseSong: "选择或拖入歌曲", audioTypes: "MP3、WAV、FLAC、M4A 等常见音频", browse: "浏览",
      lyrics: "歌词", lyricLanguage: "歌词语言", languageAuto: "自动识别", readLyrics: "读取 TXT / LRC", pasteAlso: "也可以直接粘贴", lyricsPlaceholder: "在这里粘贴完整歌词，或从上方读取 TXT / LRC 文件……", lrcOkay: "可保留 LRC 时间标签；支持中、日、英",
      exportTo: "导出格式", multiTarget: "可多选，另附人声、伴奏和节拍试听", formatsCount: "9 组格式", midiDesc: "通用音符与歌词", moreFormats: "更多格式", cevioDesc: "歌声工程", singingProject: "歌声工程", scoreExchange: "乐谱交换格式",
      start: "开始转换", submitting: "正在提交", timeHint: "耗时取决于歌曲长度与电脑性能，请保持页面开启。", processCenter: "处理中心", taskResult: "任务结果", waiting: "等待开始", resultsHere: "结果会在这里出现", resultsExplain: "提交歌曲后，可以查看实时进度、试听人声与节拍，并下载全部工程文件。",
      stepSeparate: "拆分人声与伴奏", stepMelody: "识别旋律和节拍", stepExport: "对齐歌词并导出", preparing: "正在准备任务", submitted: "任务已经提交。", summary: "识别摘要", tempo: "速度", melody: "旋律", notesUnit: "个音符", waitingRecognize: "等待识别",
      previewTitle: "人声与节拍试听", previewDesc: "从首个人声附近开始，确认旋律与节拍是否贴合。", beatPlan: "节拍方案", quickAdjust: "快速调整", customBeat: "精确设置", firstBeatSeconds: "首拍（原曲秒）", applyCustomBeat: "应用并重新导出", half: "慢一倍", double: "快一倍", earlier: "整体提前", later: "整体延后", setFirstBeat: "将当前播放位置设为第一拍",
      exports: "导出文件", downloadsLater: "文件生成后可逐项下载。", downloadAll: "下载全部", noFiles: "暂时还没有可下载文件", logs: "处理日志", copyOnIssue: "遇到问题时可复制", logsHere: "任务日志将在这里显示。", footer: "在本机完成从歌曲到演唱工程的转换",
      idle: "等待开始", queued: "等待处理", running: "处理中", completed: "已完成", failed: "处理失败", submitFailed: "提交失败", creating: "正在创建任务", filesGenerating: "文件正在生成……", generated: "已生成", download: "下载", noFileList: "任务已完成，但没有返回文件列表", allGenerated: "全部文件已经生成。", processing: "任务正在处理。",
      selectSongError: "请先选择一首歌曲。", selectFormatError: "请至少选择一种目标格式。", audioError: "请选择 MP3、WAV、FLAC、M4A 等常见音频文件。", lyricTypeError: "歌词文件仅支持 TXT 或 LRC。", serviceNoId: "服务没有返回任务编号。", couldNotStart: "无法开始任务", waitingAudio: "请先等待试听音频生成。", applyingBeat: "正在应用调整并重新导出……", adjustmentSent: "调整已提交，导出文件会自动更新。", customBeatInvalid: "请输入 20–360 之间的 BPM，以及不小于 0 的首拍秒数。", adjustmentFailed: "调整失败"
    },
    ja: {
      brand: "ボーカル工房", localOnly: "端末内で処理", uiLanguage: "表示言語", eyebrow: "ローカル・ワンクリック処理",
      headline: "1曲から、編集できる歌声プロジェクトへ", lead: "楽曲と歌詞を読み込み、出力先を選ぶだけ。ボーカル分離、メロディ認識、歌詞同期、形式変換まで自動で行います。",
      newTask: "新規タスク", prepareSong: "楽曲を準備", songFile: "楽曲ファイル", required: "必須", chooseSong: "楽曲を選択またはドロップ", audioTypes: "MP3・WAV・FLAC・M4A など", browse: "選択",
      lyrics: "歌詞", lyricLanguage: "歌詞言語", languageAuto: "自動判定", readLyrics: "TXT / LRC を読込", pasteAlso: "直接貼り付けも可能", lyricsPlaceholder: "歌詞を貼り付けるか、TXT / LRC ファイルを読み込んでください…", lrcOkay: "LRCタグ対応・中日英の歌詞に対応",
      exportTo: "出力形式", multiTarget: "複数選択可。ボーカル・伴奏・拍の試聴音源付き", formatsCount: "9形式", midiDesc: "汎用ノートと歌詞", moreFormats: "その他の形式", cevioDesc: "歌声プロジェクト", singingProject: "歌声プロジェクト", scoreExchange: "楽譜交換形式",
      start: "変換を開始", submitting: "送信中", timeHint: "所要時間は曲の長さとPC性能によります。ページを開いたままにしてください。", processCenter: "処理センター", taskResult: "タスク結果", waiting: "開始待ち", resultsHere: "結果はここに表示されます", resultsExplain: "送信後、進捗確認・試聴・プロジェクト一括ダウンロードができます。",
      stepSeparate: "ボーカルと伴奏を分離", stepMelody: "メロディと拍を認識", stepExport: "歌詞を同期して出力", preparing: "準備しています", submitted: "タスクを送信しました。", summary: "認識概要", tempo: "テンポ", melody: "メロディ", notesUnit: "ノート", waitingRecognize: "認識待ち",
      previewTitle: "ボーカルと拍の試聴", previewDesc: "最初の歌声付近から、メロディと拍を確認します。", beatPlan: "拍候補", quickAdjust: "クイック調整", customBeat: "数値で設定", firstBeatSeconds: "原曲の第1拍（秒）", applyCustomBeat: "適用して再出力", half: "半分", double: "2倍", earlier: "前へ", later: "後ろへ", setFirstBeat: "現在位置を第1拍に設定",
      exports: "出力ファイル", downloadsLater: "生成後に個別ダウンロードできます。", downloadAll: "すべて保存", noFiles: "ダウンロード可能なファイルはまだありません", logs: "処理ログ", copyOnIssue: "問題発生時にコピー", logsHere: "ログはここに表示されます。", footer: "楽曲から歌声プロジェクトまでローカルで変換",
      idle: "開始待ち", queued: "処理待ち", running: "処理中", completed: "完了", failed: "失敗", submitFailed: "送信失敗", creating: "タスクを作成中", filesGenerating: "ファイルを生成中…", generated: "生成済み", download: "保存", noFileList: "完了しましたがファイル一覧がありません", allGenerated: "すべてのファイルを生成しました。", processing: "処理中です。",
      selectSongError: "先に楽曲を選択してください。", selectFormatError: "出力形式を1つ以上選択してください。", audioError: "対応する音声ファイルを選択してください。", lyricTypeError: "歌詞ファイルは TXT / LRC のみ対応です。", serviceNoId: "タスクIDが返されませんでした。", couldNotStart: "タスクを開始できません", waitingAudio: "試聴音声の生成をお待ちください。", applyingBeat: "調整を適用して再出力しています…", adjustmentSent: "調整を送信しました。出力は自動更新されます。", customBeatInvalid: "BPM は20〜360、第1拍は0秒以上で入力してください。", adjustmentFailed: "調整に失敗しました"
    },
    en: {
      brand: "Vocal Workshop", localOnly: "Processed locally", uiLanguage: "Interface language", eyebrow: "One-click local workflow",
      headline: "Turn a song into an editable vocal project", lead: "Import a song and its lyrics, then choose your target apps. Vocal separation, melody recognition, lyric alignment, and conversion run automatically.",
      newTask: "New task", prepareSong: "Prepare your song", songFile: "Song file", required: "Required", chooseSong: "Choose or drop a song", audioTypes: "MP3, WAV, FLAC, M4A, and more", browse: "Browse",
      lyrics: "Lyrics", lyricLanguage: "Lyric language", languageAuto: "Auto detect", readLyrics: "Read TXT / LRC", pasteAlso: "Or paste directly", lyricsPlaceholder: "Paste the full lyrics here, or load a TXT / LRC file above…", lrcOkay: "LRC timestamps are supported; Chinese, Japanese, and English",
      exportTo: "Export formats", multiTarget: "Select one or more. Vocals, instrumental and beat preview included.", formatsCount: "9 format groups", midiDesc: "Universal notes and lyrics", moreFormats: "More formats", cevioDesc: "Vocal project", singingProject: "Vocal project", scoreExchange: "Score interchange",
      start: "Start conversion", submitting: "Submitting", timeHint: "Processing time depends on song length and computer performance. Keep this page open.", processCenter: "Processing center", taskResult: "Task result", waiting: "Waiting", resultsHere: "Your results will appear here", resultsExplain: "After submission, track live progress, preview vocals and beats, and download every project file.",
      stepSeparate: "Separate vocals and backing", stepMelody: "Detect melody and beats", stepExport: "Align lyrics and export", preparing: "Preparing task", submitted: "Task submitted.", summary: "Recognition summary", tempo: "Tempo", melody: "Melody", notesUnit: "notes", waitingRecognize: "Waiting",
      previewTitle: "Vocal and beat preview", previewDesc: "Starts near the first vocal so you can verify melody and beat alignment.", beatPlan: "Beat option", quickAdjust: "Quick adjust", customBeat: "Precise values", firstBeatSeconds: "First beat in song (sec)", applyCustomBeat: "Apply and re-export", half: "Half speed", double: "Double speed", earlier: "Shift earlier", later: "Shift later", setFirstBeat: "Set current position as first beat",
      exports: "Export files", downloadsLater: "Download files individually when ready.", downloadAll: "Download all", noFiles: "No downloadable files yet", logs: "Processing log", copyOnIssue: "Copy when troubleshooting", logsHere: "Task logs will appear here.", footer: "Convert songs to vocal projects entirely on this computer",
      idle: "Waiting", queued: "Queued", running: "Processing", completed: "Complete", failed: "Failed", submitFailed: "Submission failed", creating: "Creating task", filesGenerating: "Generating files…", generated: "Generated", download: "Download", noFileList: "Task completed without a file list", allGenerated: "All files have been generated.", processing: "The task is processing.",
      selectSongError: "Choose a song first.", selectFormatError: "Choose at least one target format.", audioError: "Choose a supported MP3, WAV, FLAC, M4A, AAC, or OGG file.", lyricTypeError: "Lyrics files must be TXT or LRC.", serviceNoId: "The service did not return a task ID.", couldNotStart: "Could not start task", waitingAudio: "Wait for the preview audio to be generated.", applyingBeat: "Applying the adjustment and re-exporting…", adjustmentSent: "Adjustment submitted. Export files will refresh automatically.", customBeatInvalid: "Enter a BPM from 20 to 360 and a first-beat time of 0 seconds or later.", adjustmentFailed: "Adjustment failed"
    }
  };



  const translations = {
    filledNotes:["手动填写的音符","Notes with lyrics","歌詞入力済みノート"],
    customTime:["首拍 {time} 秒","First beat {time} s","第1拍 {time} 秒"],
    viewExports:["查看导出 ↓","View exports ↓","出力を表示 ↓"],
    optional:["可选","Optional","任意"],
    replaceFile:["更换歌曲","Replace song","楽曲を変更"],
    restoredInput:["已恢复歌词和导出设置，请重新选择歌曲。","Lyrics and settings restored. Select the audio file again.","歌詞と設定を復元しました。楽曲を選び直してください。"],
    backInput:["返回编辑","Back to draft","入力に戻る"],
    emptyFile:["文件是空的，请换一首歌曲。","This file is empty. Choose another song.","空のファイルです。別の楽曲を選んでください。"],
    audioFailure:["无法读取这首歌。请更换可播放的音频，歌词和格式会保留。","Could not read this song. Choose playable audio to keep your lyrics and formats.","楽曲を読み込めません。歌詞と形式を保持して別の音声を選べます。"],
    separationFailure:["人声分离失败。请检查模型是否就绪，关闭占用内存的程序后重试。","Vocal separation failed. Check the models, free up memory and retry.","ボーカルの分離に失敗しました。モデルと空きメモリを確認して再試行してください。"],
    melodyFailure:["未能提取旋律。请检查人声是否清晰，或换一段歌曲重试。","Melody extraction failed. Try a section with clearer vocals.","メロディを抽出できません。歌声の明瞭な部分でお試しください。"],
    alignmentFailure:["歌词对齐失败。请检查歌词内容和语言后重试。","Could not align lyrics. Check the lyrics and language.","歌詞の同期に失敗しました。歌詞と言語を確認してください。"],
    exportFailure:["导出失败。请检查剩余空间和输出目录的写入权限。","Export failed. Check free space and write access to the output folder.","出力に失敗しました。空き容量と書き込み権限を確認してください。"],
    conversionFailure:["处理失败，请展开日志查看原因。","Processing failed. Open the log for details.","処理できませんでした。ログを確認してください。"],
    unavailable:["暂时无法读取导出文件。请检查输出目录和访问权限后刷新。","Check the output folder and its permissions, then refresh.","出力先とアクセス権を確認して更新してください。"],
    chunks:["已完成 {done}/{total} 段","{done}/{total} segments complete","{done}/{total} 区間完了"],
    undoBeat:["撤销上次调整","Undo last change","直前の変更を取り消す"],
    resetBeat:["恢复原速与首拍","Restore detected beat","検出した拍に戻す"],
    half:["速度 × 0.5","Tempo × 0.5","テンポ × 0.5"],double:["速度 × 2","Tempo × 2","テンポ × 2"],
    earlier:["提前 50 ms","50 ms earlier","50 ms 早める"],later:["延后 50 ms","50 ms later","50 ms 遅らせる"],
    addFormats:["追加导出格式","Add export formats","出力形式を追加"],exportMore:["生成所选格式","Export selected formats","選択した形式で出力"],
    loopNote:["循环试听","Loop clip","繰り返し試聴"],stopNote:["停止","Stop","停止"],
    previousVersion:["下载上次保存的版本","Download last saved version","保存済みの版をダウンロード"],
    saveDownload:["保存并下载","Save & download","保存してダウンロード"],
    missingDownload:["该格式已不可用，请选择其他文件。","This format is no longer available. Choose another file.","この形式は利用できません。別のファイルを選んでください。"],
    diagnostics:["下载诊断摘要（不含原始日志）","Download diagnostics without raw logs","診断情報を保存（ログを除く）"],
    melodyMidi:["旋律 MIDI","Melody MIDI","メロディ MIDI"],
    ustTitle:["经典 UST 内的工程名使用 Vocal，文件名不变。","The UST project title is Vocal. The filename is unchanged.","UST 内の曲名は Vocal です。ファイル名は変わりません。"],
    difference:["与原词差异","Original lyrics unmatched","原詞との差分"],
    diffHint:["原词中有 {count} 个单元与改写后的歌词不同，请按需核对。","{count} original units differ from your edits. Review if needed.","編集により原詞と {count} か所異なります。必要に応じて確認してください。"],
    updated:["已更新试听和导出文件。","Preview and exports updated.","試聴と出力を更新しました。"],
    savedPreview:["试听片段已更新。","Preview updated.","試聴区間を更新しました。"],
    updating:["正在更新…","Updating…","更新中…"],
    sessionDraft:["草稿只在当前页面有效，请及时保存。","Draft available only on this page. Save your edits soon.","このページのみ有効な下書きです。変更を保存してください。"],
    currentFile:["当前文件","Current file","現在のファイル"],
    confirmReplace:["用此任务的歌词和设置替换当前未提交的内容？","Replace your current draft with the lyrics and settings from this task?","現在の下書きをこのタスクの歌詞と設定に置き換えますか？"],
    workflowLabel:["处理步骤","Processing steps","処理手順"],setupProgressLabel:["模型下载进度","Model download progress","モデルのダウンロード進捗"],taskProgressLabel:["任务进度","Task progress","タスクの進捗"],
    workspaceTitle:["从歌曲到演唱工程","From song to vocal project","楽曲から、歌声プロジェクトへ"],
    importSong:["导入歌曲","Import a song","楽曲を読み込む"],lyricsOptional:["歌词可选","Lyrics are optional","歌詞は任意"],
    processingStep:["自动处理","Process","自動処理"],reviewStep:["校对与下载","Review & download","確認・保存"],
    recentTasks:["最近任务","Recent tasks","最近のタスク"],refresh:["刷新","Refresh","更新"],showMore:["显示更多","Show more","もっと表示"],
    historyEmpty:["还没有任务。转换后可以随时从这里继续。","Your conversions will be available here.","変換後はここから再開できます。"],
    historyError:["暂时无法读取历史任务。","Could not load recent tasks.","履歴を読み込めませんでした。"],
    draftHint:["工程可继续编辑，导入后建议校对旋律和歌词。","Check the melody and lyrics after importing your editable project.","読み込み後にメロディと歌詞を確認・編集できます。"],
    copyPath:["复制路径","Copy path","パスをコピー"],copiedPath:["已复制","Copied","コピーしました"],
    selectPath:["请手动复制选中的路径","Copy the selected path manually","選択したパスをコピーしてください"],
    outputLocation:["输出位置","Saved to","保存先"],advancedOptions:["导出设置","Export settings","出力設定"],
    quantization:["音符量化","Quantization","クオンタイズ"],noQuantization:["不量化","No quantization","クオンタイズなし"],
    quantizeHint:["让音符贴近节拍网格；完成后仍可修改。","Snap notes to the beat grid. You can change this later.","ノートを拍に揃えます。完了後も変更できます。"],
    timeHint:["任务自动保存在本机，刷新后可以继续查看。","Tasks are saved locally. Refresh and return anytime.","タスクは端末に保存されます。更新後も再開できます。"],
    cancelTask:["取消任务","Cancel task","キャンセル"],retryTask:["重新处理","Try again","再処理"],
    cancelling:["正在取消","Cancelling","停止中"],cancelled:["已取消","Cancelled","キャンセル済み"],interrupted:["已中断","Interrupted","中断"],
    reviewLyrics:["校对歌词","Review lyrics","歌詞を確認"],
    lyricReviewHint:["试听音符附近的片段，修改歌词后保存。连音使用 “-”。","Listen near a note, edit its lyric, then save. Use “-” for a slur.","ノート付近を試聴し、歌詞を編集して保存します。連音は “-” を使います。"],
    previewStart:["试听起点（秒）","Start in song (sec)","原曲の開始位置（秒）"],previewLength:["片段长度","Clip length","試聴の長さ"],
    updatePreview:["更新试听","Update preview","試聴を更新"],waveformLabel:["整首歌的人声波形","Full-song vocal waveform","楽曲全体のボーカル波形"],
    waveformHint:["点击波形选择片段，再点“更新试听”；也可直接输入起点。","Click the waveform to select a clip, then update the preview. Or enter a start time.","波形で区間を選び、試聴を更新します。開始位置の入力も可能です。"],
    applyQuantization:["应用量化","Apply quantization","適用"],searchLyrics:["搜索歌词","Search lyrics","歌詞を検索"],search:["搜索","Search","検索"],
    saveLyrics:["保存并重新导出","Save & re-export","保存して再出力"],previous:["上一页","Previous","前へ"],next:["下一页","Next","次へ"],listenHere:["试听","Listen","試聴"],
    noNotes:["没有找到音符，试试其他歌词或清空搜索。","No notes found. Change or clear the search.","ノートが見つかりません。検索語を変更してください。"],
    checking:["检查环境…","Checking models…","モデル確認中…"],ready:["模型已就绪","Models ready","モデル準備完了"],notReady:["模型尚未就绪","Models not ready","モデル未準備"],
    offline:["本地服务未连接","Local service offline","ローカルサービス未接続"],
    installHint:["首次使用，请在下方准备模型。完成后即可开始转换。","Prepare the models below to start converting songs.","下の画面でモデルを準備すると変換を開始できます。"],
    manageModels:["模型管理","Models","モデル管理"],setupRestart:["运行环境已更改。请关闭启动窗口，再双击 start.bat 继续使用。","The runtime changed. Close the launcher window, then open start.bat again.","実行環境を更新しました。起動ウィンドウを閉じ、start.bat を再度開いてください。"],setupFailed:["准备未完成，请查看原因并重试。","Setup incomplete. Review the error and retry.","準備が完了しませんでした。原因を確認して再試行してください。"],
    collapse:["收起","Collapse","閉じる"],expand:["展开","Expand","開く"],
    showLess:["收起至最近 {count} 项","Show only the latest {count}","最新 {count} 件のみ表示"],
    setupReadyIntro:["可直接转换歌曲，无需再次下载模型。","You can convert songs without downloading the models again.","モデルの再ダウンロードは不要です。このまま楽曲を変換できます。"],
    setupMaintenance:["修复或重新配置","Repair or reconfigure","修復・再設定"],
    setupAgain:["重新准备","Run setup again","再セットアップ"],
    setupRunning:["模型准备中","Preparing models","モデル準備中"],
    setupEyebrow:["只需准备一次","One-time setup","初回のみの準備"],setupTitle:["下载模型，开始创作","Get the models. Start creating.","モデルを準備して創作を始める"],
    setupIntro:["程序会自动准备所需环境和模型，无需寻找文件或配置目录。之后在本机处理歌曲。","The app prepares its runtime and models automatically. No files or folders to configure; songs are processed locally.","環境とモデルを自動で準備します。ファイルやフォルダーの設定は不要で、楽曲は端末内で処理されます。"],
    setupSeparation:["人声分离","Vocal separation","ボーカル分離"],setupGame:["旋律识别","Melody recognition","メロディ認識"],setupAlignment:["歌词对齐","Lyric alignment","歌詞の同期"],
    setupDiskHint:["连同运行环境和缓存，建议预留 20 GB。文件保存在程序目录，升级时可复用。","Allow 20 GB for models, runtime and cache. Files stay in the app folder for reuse.","モデル、実行環境、キャッシュ用に 20 GB の空き容量を推奨します。ファイルはアプリのフォルダーに保存されます。"],
    setupConsent:["我已了解 GAME 模型仅限符合其非商业许可的用途。","I understand that GAME's model is restricted to uses permitted by its noncommercial license.","GAME モデルの用途は非商用ライセンスで許可された範囲に限られることを確認しました。"],
    setupReadTerms:["阅读模型许可与下载来源","Read model terms and sources","モデルの利用条件と入手元"],setupDevice:["运行设备","Device","実行デバイス"],setupAuto:["自动选择（推荐）","Automatic (recommended)","自動選択（推奨）"],
    setupStart:["下载并准备","Download & prepare","ダウンロードして準備"],setupCancel:["暂停准备","Pause setup","準備を一時停止"],setupRetry:["继续准备 / 重试","Resume / retry","再開・再試行"],setupDetails:["安装日志","Setup log","インストールログ"],
    setupRuntime:["正在准备运行环境，首次下载可能需要一些时间…","Preparing the runtime. The first download can take a while…","実行環境を準備中です。初回のダウンロードには時間がかかる場合があります…"],
    setupVerify:["正在检查模型完整性…","Verifying the models…","モデルを検証中…"],setupCancelled:["已暂停。再次点击即可继续，已完成的模型会保留。","Paused. Resume when ready; completed models are kept.","一時停止しました。準備済みのモデルを保持して再開できます。"],setupDone:["模型已就绪，可以开始创作。","Models ready. You can start creating.","準備が完了しました。創作を始められます。"],
    thirdParty:["第三方声明","Third-party notices","第三者の表記"],modelTerms:["模型许可","Model terms","モデル利用条件"],noWarranty:["不提供担保","No warranty","無保証"],
    uploading:["正在上传歌曲…","Uploading song…","楽曲を送信中…"],queueHint:["任务已保存，正在等待处理。","Task saved and waiting to start.","保存しました。処理開始を待っています。"],
    processingHint:["正在本机处理，可以刷新页面或从最近任务继续查看。","Processing locally. You can refresh or reopen from recent tasks.","端末内で処理しています。更新後も履歴から確認できます。"],
    cancellingHint:["取消请求已收到，将在当前计算步骤结束后停止。","Cancellation requested. Processing stops after the current computation.","現在の計算が終わると停止します。"],
    cancelledHint:["任务已停止，可以重新处理原始歌曲。","The task stopped. You can process the original song again.","停止しました。元の楽曲を再処理できます。"],
    restoredHint:["服务曾在处理期间退出，可以重新处理原始歌曲。","The service stopped during processing. You can try again.","処理中にサービスが終了しました。再処理できます。"],
    finishedHint:["先试听、校对，再下载目标工程。","Listen and review, then download your project.","試聴・確認してから保存してください。"],
    adjustingHint:["正在更新试听与工程文件，上一版结果会保留到更新成功。","Updating preview and exports. The previous result is kept until this succeeds.","試聴と出力を更新中です。成功するまで前の結果を保持します。"],
    matched:["已匹配","Matched","割当済み"],unmatched:["待校对","To review","要確認"],noLyrics:["无歌词","No lyrics","歌詞なし"],
    qualityTemplate:["{count} 个歌词单元尚未匹配，可在下方查看并手动修改音符歌词。","{count} lyric units are unassigned. Review them and edit note lyrics below.","{count} 個の歌詞が未割当です。下で確認して編集できます。"],
    previewTemplate:["原曲 {start}–{end} · 人声 + 节拍","Song {start}–{end} · vocals + beats","原曲 {start}–{end} · ボーカル + 拍"],
    elapsed:["已用时","Elapsed","経過"],filesTemplate:["{count} 个文件，自动保存在本机","{count} files, saved locally","{count} ファイルを端末に保存"],
    projectFiles:["目标工程","Target projects","歌声プロジェクト"],audioFiles:["人声与伴奏","Vocals & instrumental","ボーカル・伴奏"],
    supportingFiles:["其他文件","Other files","その他のファイル"],copiedResult:["已保留上一版结果：","Previous result preserved: ","前の結果を保持しました："],
    instrumental:["伴奏","Instrumental","伴奏"],vocals:["人声","Vocals","ボーカル"],lyricMidi:["带歌词 MIDI","MIDI with lyrics","歌詞付き MIDI"],
    rawMidi:["原始 MIDI","Raw MIDI","未量子化 MIDI"],quantizedMidi:["量化 MIDI","Quantized MIDI","量子化 MIDI"],
    notesCsv:["音符表","Note table","ノート表"],projectJson:["工程数据","Project data","プロジェクトデータ"],previewFile:["节拍试听","Beat preview","拍の試聴"],readmeFile:["导出说明","Export guide","出力ガイド"],
    original:["原速","Original","原速"],halfCandidate:["半速","Half","半速"],doubleCandidate:["倍速","Double","倍速"],customCandidate:["自定义","Custom","カスタム"],
    pageTemplate:["{start}–{end} / {total} 个音符","{start}–{end} / {total} notes","{start}–{end} / {total} ノート"],
    savedEdits:["歌词已保存，导出文件已更新。","Lyrics saved and exports updated.","歌詞を保存して再出力しました。"],
    unsavedTemplate:["{count} 个音符有未保存修改（已暂存在本机）。","{count} edited notes are not saved yet (draft kept locally).","{count} ノートが未保存です（下書きは端末に保持）。"],
    retryConnection:["连接暂时中断，正在重试…","Connection lost. Retrying…","接続が切れました。再試行中…"],
    firstBeatTooLate:["首拍时间不能晚于歌曲结束时间。","The first beat cannot be after the song ends.","第1拍を楽曲終了より後に設定できません。"],
    previewInvalid:["请输入歌曲范围内的试听起点。","Enter a start time within the song.","楽曲内の開始位置を入力してください。"],
    tooLarge:["音频文件不能超过 2 GB。","Audio files must be smaller than 2 GB.","音声ファイルは 2 GB 以下にしてください。"],
    footerNote:["保留原曲，从可编辑的初稿继续创作。","Keep the original. Continue from an editable draft.","原曲を残して、編集できる下書きから創作を続ける。"],
    legacyUst:["中文等无法无损写入经典 UST 时，使用 USTX。","Use USTX for lyrics that classic UST cannot preserve.","従来の UST で保存できない歌詞には USTX を使用してください。"],
    legacyVsq:["旧版 VSQ 无法无损保存的歌词，已保留在 VPR / VSQX 中。","Lyrics unsupported by legacy VSQ are preserved in VPR / VSQX.","旧 VSQ 非対応の歌詞は VPR / VSQX に保存しました。"],
    refreshMissing:["这个任务已不可用，请从最近任务选择或新建任务。","This task is unavailable. Choose a recent task or create a new one.","このタスクは利用できません。履歴から選ぶか、新規作成してください。"],
    chars:["字","chars","文字"],lines:["行","lines","行"],modified:["已重新导出","Re-exported","再出力済み"]
  };
  Object.entries(translations).forEach(([key, values]) => ["zh-CN", "en", "ja"].forEach((language, i) => copy[language][key] = values[i]));
  const $ = id => document.getElementById(id);
  const storage = {
    get(key) { try { return localStorage.getItem(key); } catch { return null; } },
    set(key, value) { try { localStorage.setItem(key, value); } catch { /* Storage may be disabled. */ } },
    remove(key) { try { localStorage.removeItem(key); } catch { /* No stored draft. */ } }
  };
  let uiLanguage = new URLSearchParams(location.search).get("lang") || storage.get("midimidi-language") || (navigator.language.startsWith("ja") ? "ja" : navigator.language.startsWith("en") ? "en" : "zh-CN");
  if (!copy[uiLanguage]) uiLanguage = "zh-CN";
  const t = (key, values = {}) => Object.entries(values).reduce((text, pair) => text.replaceAll("{" + pair[0] + "}", String(pair[1])), copy[uiLanguage][key] || copy["zh-CN"][key] || key);
  const stages = {
    "等待处理":["queued","queued"],"正在准备":["preparing","preparing"],"读取歌曲":["Reading song","楽曲を読込中"],
    "拆分人声与伴奏":["Separating vocals and instrumental","ボーカルと伴奏を分離中"],"识别节拍":["Detecting beats","拍を検出中"],
    "提取演唱旋律":["Extracting the melody","メロディを抽出中"],"填入歌词":["Aligning lyrics","歌詞を同期中"],
    "生成目标文件":["Exporting projects","プロジェクトを出力中"],"重新导出":["Updating exports","再出力中"],
    "已重新导出":["modified","modified"],"处理完成":["completed","completed"],"处理失败":["failed","failed"],
    "正在取消":["cancelling","cancelling"],"已取消":["cancelled","cancelled"],"任务已中断":["interrupted","interrupted"]
  };
  let selectedAudioFile = null, selectedLyricsName = "", currentJob = null, health = null, submitting = false, requestBusy = false;
  const HISTORY_PREVIEW = 5;
  let pollTimer = null, pollGeneration = 0, historyJobs = [], allHistory = false, historyFetched = 0;
  let waveformData = null, waveformJobId = null, waveformLoading = null, previewRevision = null;
  let notesResult = null, notesOffset = 0, notesQuery = "", notesGeneration = 0, notesRevision = null, pendingLyricSave = null;
  // null follows setup status. An explicit choice survives progress polls and language changes.
  let setupState = {status:"idle",phase:"runtime"}, setupTimer = null, setupBusy = false, setupPanelOpen = null;
  const preparingModels=()=>["running","cancelling"].includes(setupState.status);
  let audioError="", notesIndex=null, pendingAction=null, historyKey="", playingNote=null;
  const volatileEdits=new Map();
  const active = job => job && ["queued","running","cancelling"].includes(job.status);
  const number = (value, digits = 1) => Number.isFinite(Number(value)) ? Number(value).toLocaleString(uiLanguage,{maximumFractionDigits:digits}) : "—";
  const time = seconds => { const value = Math.max(0, Math.floor(Number(seconds)||0)); return Math.floor(value/60) + ":" + String(value%60).padStart(2,"0"); };
  function element(tag, className, text) { const node=document.createElement(tag); if(className) node.className=className; if(text!==undefined) node.textContent=text; return node; }
  function showError(id,text) { $(id).textContent=text||""; $(id).hidden=!text; }
  function formatBytes(value) { return value<1024 ? value+" B" : value<1048576 ? number(value/1024)+" KB" : number(value/1048576)+" MB"; }
  async function api(url,options={}) {
    const response=await fetch(url,{cache:"no-store",...options,signal:AbortSignal.timeout(90000)});
    let payload; try { payload=await response.json(); } catch { payload={}; }
    if(!response.ok) { const error=new Error(typeof payload.detail==="string"?payload.detail:t("couldNotStart")+" ("+response.status+")"); error.status=response.status; throw error; }
    return payload;
  }
  const jobUrl=(id=currentJob?.id)=>"/api/jobs/"+encodeURIComponent(id);
  function safeUrl(value) { try { const url=new URL(value,location.href); return url.origin===location.origin && ["http:","https:"].includes(url.protocol)?url.href:""; } catch { return ""; } }


  const inputKey="midimidi-input";
  const chosenTargets=()=>Array.from(document.querySelectorAll('input[name="targets"]:checked'),input=>input.value);
  function hasInput() {
    return !!(selectedAudioFile||$("lyrics-text").value||$("lyric-language").value!=="auto"||
      $("initial-grid").value!=="1/16"||chosenTargets().join(",")!=="midi"||!$("draft-restored").hidden);
  }
  function rememberInput() {
    // Only form values belong in session storage. A local File must be picked again on reload.
    try {
      if(!hasInput()) sessionStorage.removeItem(inputKey);
      else sessionStorage.setItem(inputKey,JSON.stringify({lyrics:$("lyrics-text").value,targets:chosenTargets(),
        options:{lyric_language:$("lyric-language").value,quantize_grid:$("initial-grid").value}}));
    } catch { /* Keep the live form when storage is disabled. */ }
  }
  function restoreInput(data) {
    if(!data||!Array.isArray(data.targets)) return;
    $("lyrics-text").value=data.lyrics||"";
    $("lyric-language").value=data.options?.lyric_language||"auto";
    $("initial-grid").value=data.options?.quantize_grid||"1/16";
    document.querySelectorAll('input[name="targets"]').forEach(node=>node.checked=data.targets.includes("all")||data.targets.includes(node.value));
    $("draft-restored").hidden=false;
  }
  function clearInput() {
    $("job-form").reset(); selectedAudioFile=null; selectedLyricsName=""; audioError="";
    $("draft-restored").hidden=true; document.querySelector(".format-more").open=false;
    rememberInput();
  }
  async function replaceFile() {
    const id=currentJob?.id;
    if(!id||requestBusy) return;
    if(hasInput()&&!confirm(t("confirmReplace"))) return;
    requestBusy=true; renderBusy();
    try {
      const data=await api(jobUrl(id)+"/input-settings");
      if(currentJob?.id!==id) return;
      clearInput(); restoreInput(data); rememberInput(); newTask(); $("audio-file").focus();
    } catch(error) { if(currentJob?.id===id) showError("operation-error",error.message); }
    finally { requestBusy=false; renderBusy(); }
  }
  function renderFileSelection() {
    showError("audio-error",audioError?t(audioError):"");
    $("audio-file").setAttribute("aria-invalid",String(!!audioError));
    $("audio-drop").querySelector(".file-drop-action").textContent=t(selectedAudioFile?"replaceFile":"browse");
    $("audio-file-title").textContent=selectedAudioFile?selectedAudioFile.name:t("chooseSong");
    $("audio-file-meta").textContent=selectedAudioFile?selectedAudioFile.name.split(".").pop().toUpperCase()+" · "+formatBytes(selectedAudioFile.size):"MP3 / WAV / FLAC / M4A / AAC / OGG";
    $("audio-drop").classList.toggle("has-file",!!selectedAudioFile);
    $("lyrics-file-name").textContent=selectedLyricsName; $("lyrics-file-name").title=selectedLyricsName;
    const value=$("lyrics-text").value, lines=value.split(/\r?\n/).filter(line=>line.trim()).length;
    $("lyrics-count").textContent=value.replace(/\s/g,"").length+" "+t("chars")+(lines?" · "+lines+" "+t("lines"):"");
    const more=document.querySelectorAll(".format-more input:checked").length;
    $("extra-target-count").textContent=more?"+"+more:"";
    showError("target-error",chosenTargets().length?"":t("selectFormatError")); renderSubmit();
  }
  function renderSubmit() {
    const running=preparingModels();
    $("submit-button").disabled=submitting||!selectedAudioFile||!chosenTargets().length||!health?.product_ready||running;
    $("submit-button").querySelector(".primary-button-label").textContent=t(submitting?"uploading":"start");
    $("environment-status").textContent=t(health===null?"checking":health.offline?"offline":running?"setupRunning":health.product_ready?"ready":"notReady");
    $("environment-status").classList.toggle("is-ready",!!health?.product_ready&&!running);
  }
  async function checkHealth() {
    try { health=await api("/api/health"); renderOutputPath(); showError("app-alert",""); }
    catch { health={offline:true}; showError("app-alert",t("offline")); }
    renderSetup();
  }
  function setSetupPanel(open) {
    setupPanelOpen=open;
    renderSetup();
    if(open) {
      $("collapse-setup").focus({preventScroll:true});
      $("model-setup").scrollIntoView({block:"nearest"});
    } else {
      $("manage-models").focus();
    }
  }
  function renderSetup() {
    renderSubmit();
    const running=preparingModels(), retry=["failed","cancelled"].includes(setupState.status);
    const ready=!!health?.product_ready&&!running&&!retry&&!setupState.restart_required;
    const panel=$("model-setup"), options=$("setup-options");
    panel.hidden=!health||!!health.offline||!(setupPanelOpen??!ready);
    $("manage-models").disabled=!health || !!health.offline;
    $("manage-models").setAttribute("aria-expanded",String(!panel.hidden));
    if(panel.hidden||panel.classList.contains("is-ready")!==ready) options.open=!ready;
    panel.classList.toggle("is-ready",ready);
    options.querySelector("summary").hidden=!ready;
    $("setup-title").textContent=t(ready?"ready":running?"setupRunning":"setupTitle");
    $("setup-intro").textContent=t(ready?"setupReadyIntro":"setupIntro");
    $("setup-start").disabled=running || setupBusy || !!setupState.restart_required || !$("setup-consent").checked;
    $("setup-start").textContent=t(retry?"setupRetry":ready?"setupAgain":"setupStart");
    $("setup-cancel").hidden=!running; $("setup-cancel").disabled=setupState.status==="cancelling" || setupBusy;
    $("setup-device").disabled=running; $("setup-consent").disabled=running;
    $("setup-progress-panel").hidden=setupState.status==="idle";
    const labels={runtime:"setupRuntime",separation:"setupSeparation",game:"setupGame",alignment:"setupAlignment",verify:"setupVerify"};
    let label=t(setupState.status==="completed"?"setupDone":setupState.status==="failed"?"setupFailed":setupState.status==="cancelled"?"setupCancelled":setupState.status==="cancelling"?"cancelling":labels[setupState.phase]||"setupRuntime");
    if(setupState.restart_required) label=t("setupRestart");
    const progress=setupState.progress;
    if(running && progress?.total>0) { const percent=Math.min(100,progress.done/progress.total*100); $("setup-progress").value=percent; label+=" · "+t("currentFile")+" "+number(percent,0)+"% · "+formatBytes(progress.done)+" / "+formatBytes(progress.total); }
    else if(running) $("setup-progress").removeAttribute("value"); else $("setup-progress").value=setupState.status==="completed"?100:0;
    $("setup-status").textContent=label; $("setup-log").textContent=setupState.log||"";
    showError("setup-error",setupState.error||"");
  }
  async function refreshSetup() {
    clearTimeout(setupTimer);
    try {
      const previous=setupState.status;
      setupState=await api("/api/model-setup");
      if(previous!==setupState.status) {
        if(setupState.status==="completed"&&!setupState.restart_required) setupPanelOpen=null;
        await checkHealth();
      } else renderSetup();
    }
    catch { /* The health indicator handles a stopped local service. */ }
    if(preparingModels()) setupTimer=setTimeout(refreshSetup,1500);
  }
  function renderHistory() {
    const key=JSON.stringify([uiLanguage,allHistory,historyJobs]);
    if(key===historyKey) return;
    historyKey=key;
    $("history-list").replaceChildren(); $("history-empty").textContent=historyJobs.length?"":t("historyEmpty"); $("history-empty").hidden=!!historyJobs.length;
    const more=$("more-history");
    more.hidden=historyJobs.length<=HISTORY_PREVIEW;
    more.setAttribute("aria-expanded",String(allHistory));
    more.textContent=allHistory?t("showLess",{count:HISTORY_PREVIEW}):t("showMore");
    const visible=allHistory?historyJobs:historyJobs.slice(0,HISTORY_PREVIEW);
    visible.forEach(job=>{
      const item=element("li"), button=element("button","history-item"); button.type="button"; button.dataset.status=job.status; button.title=job.title;
      button.append(element("strong","",job.title),element("small","",new Date(job.created_at).toLocaleString(uiLanguage,{month:"short",day:"numeric",hour:"2-digit",minute:"2-digit"})),element("span","history-status",t(job.status)));
      button.addEventListener("click",()=>openJob(job.id)); item.append(button); $("history-list").append(item);
    });
  }
  async function refreshHistory() {
    historyFetched=Date.now();
    try { const data=await api("/api/jobs?compact=true"); historyJobs=data.jobs||[]; renderHistory(); }
    catch { historyKey=""; $("history-empty").hidden=false; $("history-empty").textContent=t("historyError"); }
  }
  function workflow(step) {
    document.querySelectorAll("[data-step]").forEach(node=>{
      const selected=node.dataset.step===step; node.classList.toggle("is-current",selected);
      if(selected) node.setAttribute("aria-current","step"); else node.removeAttribute("aria-current");
    });
  }
  function rememberJob(id) {
    storage.set("midimidi-current-job",id);
    const url=new URL(location.href); url.searchParams.set("job",id); history.replaceState(null,"",url);
  }
  function stopPolling() { clearTimeout(pollTimer); pollTimer=null; pollGeneration+=1; }
  function schedulePoll() {
    clearTimeout(pollTimer); if(!active(currentJob)) return;
    const generation=pollGeneration,id=currentJob.id;
    pollTimer=setTimeout(async()=>{
      try {
        const job=await api(jobUrl(id));
        if(generation!==pollGeneration||currentJob?.id!==id) return;
        currentJob=job; renderJob(); if(active(job)) schedulePoll(); else refreshHistory();
      } catch(error) {
        if(generation!==pollGeneration||currentJob?.id!==id) return;
        if(error.status===404) { newTask(); showError("app-alert",t("refreshMissing")); return; }
        $("job-message").textContent=t("retryConnection"); pollTimer=setTimeout(schedulePoll,RETRY_INTERVAL_MS);
      }
    },currentJob.operation==="adjustment"?300:POLL_INTERVAL_MS);
  }
  async function openJob(id) {
    if(submitting||requestBusy) return;
    stopPolling(); const generation=pollGeneration; showError("app-alert","");
    try {
      const job=await api(jobUrl(id)); if(generation!==pollGeneration) return;
      resetResult(); currentJob=job;
      rememberJob(id); renderJob(); schedulePoll(); window.scrollTo({top:0,behavior:"instant"});
    } catch(error) {
      if(generation!==pollGeneration) return;
      if(error.status===404) { storage.remove("midimidi-current-job"); const url=new URL(location.href); url.searchParams.delete("job"); history.replaceState(null,"",url); }
      showError("app-alert",error.status===404?t("refreshMissing"):error.message);
    }
  }
  function stageText(job) {
    if(uiLanguage==="zh-CN") return job.stage||t(job.status);
    const value=stages[job.stage]?.[uiLanguage==="en"?0:1]; return value?t(value):t(job.status);
  }
  function renderBusy() {
    if(!currentJob) return;
    const busy=requestBusy||!!active(currentJob);
    document.querySelectorAll(".editing-column button, .editing-column input, .editing-column select, .exports-panel button, .exports-panel input").forEach(node=>node.disabled=busy);
    $("undo-beat").disabled=busy||!currentJob.summary?.can_undo;
    $("export-more").disabled=busy||!$("format-choices").querySelector(":checked");
    $("download-all").disabled=busy||!currentJob.files?.length;
    $("cancel-job").disabled=requestBusy||currentJob.status==="cancelling";
    $("retry-job").disabled=$("replace-file").disabled=requestBusy;
    if(!busy && notesResult) { $("notes-prev").disabled=notesResult.offset===0; $("notes-next").disabled=notesResult.offset+notesResult.notes.length>=notesResult.total; }
    renderEditStatus();
  }
  function renderJob() {
    if(!currentJob) return;
    const job=currentJob,summary=job.summary||{},busy=active(job);
    document.querySelector('.page').classList.add('has-task');
    const progressPanel=document.querySelector(".progress-panel");
    progressPanel.hidden=job.status==="completed";
    progressPanel.classList.toggle("is-stopped",!busy);
    $("new-task").textContent=t(hasInput()?"backInput":"newTask");
    $("home-view").hidden=true; $("result-card").hidden=false; $("new-task").hidden=false; workflow(job.status==="completed"?"result":job.error_code==="audio"?"prepare":"process");
    $("song-summary").textContent=job.source_name||job.title;
    $("status-badge").textContent=t(job.status); $("status-badge").dataset.status=job.status; $("progress-stage").textContent=stageText(job);
    const progress=job.status==="completed"?100:Math.max(0,Math.min(100,Number(job.progress)||0));
    $("progress-percent").textContent=progress+"%"; $("progress-bar").style.width=progress+"%"; $("progress-track").setAttribute("aria-valuenow",String(progress));
    const hint=job.status==="cancelling"?"cancellingHint":job.status==="queued"?"queueHint":busy?(job.operation==="adjustment"?"adjustingHint":"processingHint"):job.status==="completed"?"finishedHint":job.status==="cancelled"?"cancelledHint":"restoredHint";
    const segment=job.stage_progress;
    $("stage-progress").textContent=busy&&segment?.total?[segment.device,t("chunks",segment)].filter(Boolean).join(" · "):"";
    const failure=job.error_code? t(job.error_code+"Failure") : job.error||t("conversionFailure");
    $("job-message").textContent=job.status==="failed"?failure:t(hint);
    $("diagnostic").href=jobUrl()+"/diagnostics";
    $("unavailable").hidden=!job.result_unavailable;
    const replaceFirst=job.error_code==="audio";
    $("replace-file").hidden=!["failed","cancelled","interrupted"].includes(job.status);
    $("replace-file").className=replaceFirst?"primary-button":"secondary-button";
    $("retry-job").className=replaceFirst?"secondary-button":"primary-button";
    $("cancel-job").hidden=!busy; $("retry-job").hidden=!["failed","cancelled","interrupted"].includes(job.status);
    showError("operation-error",job.last_operation_error?t("copiedResult")+job.last_operation_error:"");
    $("job-id-label").textContent=job.id; $("job-id-label").title=job.id;
    $("job-log").textContent=[job.log_text||"",...(job.warnings||[]),job.error||""].filter(Boolean).join("\n");
    const hasResult=!!summary.note_count&&(job.files||[]).length>0; $("result-content").hidden=!hasResult;
    if(hasResult) {
      $("metric-bpm").textContent=number(summary.bpm,2); $("metric-notes").textContent=number(summary.note_count,0);
      const filled=summary.lyric_filled_count||0;
      $("metric-lyrics").textContent=summary.lyric_token_count||filled?number(summary.lyric_token_count||filled,0):"—";
      $("metric-lyrics-detail").textContent=summary.lyric_token_count?t("matched")+" "+number(summary.matched_lyrics??summary.lyric_filled_count,0)+" · "+t(summary.edited?"difference":"unmatched")+" "+number(summary.unmatched_lyrics??summary.unmatched_lyric_count??0,0):t(filled?"filledNotes":"noLyrics");
      const unmatched=Number(summary.unmatched_lyrics??summary.unmatched_lyric_count??0);
      $("edit-notes").hidden=unmatched>0;
      $("quality-notice").hidden=unmatched===0; $("quality-text").textContent=t(summary.edited?"diffHint":"qualityTemplate",{count:unmatched}); $("lyric-review-count").textContent=unmatched?t(summary.edited?"difference":"unmatched")+" "+unmatched:"";
      renderFiles(); renderFormats(); renderPreview(); renderCandidates();
      finishAdjustment(job);
      const revision=job.id+":"+(summary.export_revision||job.updated_at);
      if(!busy&&notesRevision!==revision) {
        notesRevision=revision; notesIndex=null; notesResult=null;
        if($("lyric-review").open) loadNotes(notesOffset);
      }
    }
    renderElapsed(); renderBusy();
  }
  function renderElapsed() {
    if(!currentJob||!active(currentJob)) { $("job-elapsed").textContent=""; return; }
    $("job-elapsed").textContent=t("elapsed")+" "+time((Date.now()-Date.parse(currentJob.operation_started_at||currentJob.created_at))/1000);
  }
  function renderFormats() {
    const targets=currentJob.targets||[], options=$("format-choices");
    const key=JSON.stringify([currentJob.id, targets]);
    if(options.dataset.key===key) return;
    options.dataset.key=key; options.replaceChildren(); $("add-formats").open=false;
    document.querySelectorAll(".target-fieldset .target-option").forEach(label=>{
      const copy=label.cloneNode(true), box=copy.querySelector("input");
      if(targets.includes("all")||targets.includes(box.value)||box.value==="midi") return;
      box.name="new-targets"; box.checked=false;
      options.append(copy);
    });
    $("add-formats").hidden=!options.childElementCount;
  }
  function download(name) {
    const url=name==="*"?jobUrl()+"/download":currentJob.files?.find(file=>file.name===name)?.url;
    if(!url||!safeUrl(url)) { showError("operation-error",t("missingDownload")); return; }
    const target=new URL(url,location.href),link=element("a");
    if(currentJob.summary.export_revision) target.searchParams.set("revision",currentJob.summary.export_revision);
    link.href=target.href; link.download=name==="*"?"":name;
    document.body.append(link); link.click(); link.remove();
  }
  async function saveLyricsOrDownload(name=null) {
    if(!currentJob||active(currentJob)||requestBusy) return;
    const changes=Object.entries(edits()).map(([id,lyric])=>({id:Number(id),lyric}));
    if(!changes.length) { if(name) download(name); return; }
    const pending={id:currentJob.id,revision:currentJob.summary.export_revision,changes,name};
    pendingLyricSave=pending;
    if(!await mutate({action:"lyrics",changes})&&pendingLyricSave===pending) pendingLyricSave=null;
  }
  function finishAdjustment(job) {
    if(active(job)) return;
    const pending=pendingLyricSave;
    if(pending?.id===job.id) {
      pendingLyricSave=null;
      if(!job.last_operation_error&&job.summary.export_revision!==pending.revision) {
        const draft=edits();
        for(const {id,lyric} of pending.changes) if(draft[id]===lyric) delete draft[id];
        storeEdits(draft); delete $("notes-feedback").dataset.draft; $("notes-feedback").textContent=t("savedEdits");
        if(pending.name) download(pending.name);
      }
    }
    if(pendingAction) {
      $("beat-feedback").textContent=job.last_operation_error?"":t(pendingAction==="preview"?"savedPreview":"updated");
      pendingAction=null;
    }
    if(job.last_operation_error) $("notes-feedback").textContent=t("copiedResult")+job.last_operation_error;
  }
  function fileTitle(file) {
    if(file.name==="lyric.mid"&&!currentJob.summary.lyric_filled_count) return t("melodyMidi");
    const names={"instrumental.wav":"instrumental","vocals.wav":"vocals","lyric.mid":"lyricMidi","raw.mid":"rawMidi","quantized.mid":"quantizedMidi","notes.csv":"notesCsv","project.json":"projectJson","preview_click.wav":"previewFile","README.txt":"readmeFile"};
    const apps={ustx:"OpenUtau",ust:"UTAU",vpr:"VOCALOID",vsqx:"VOCALOID",vsq:"VOCALOID",svp:"Synthesizer V",s5p:"Synthesizer V",ccs:"CeVIO",dv:"DeepVocal",tssln:"VoiSona",ufdata:"ACE Studio",musicxml:"MusicXML"};
    const ext=file.name.split(".").pop().toLowerCase(); if(ext==="musicxml") return "MusicXML"; return names[file.name]?t(names[file.name]):apps[ext]?apps[ext]+" · "+ext.toUpperCase():file.name;
  }
  function renderOutputPath() {
    const root=health?.output_root, path=$("output-path");
    $("output-location").hidden=!root||!currentJob;
    if(!root||!currentJob) return;
    const separator=root.includes("\\")?"\\":"/";
    const value=[root.replace(/[\\/]$/,""),currentJob.id,"exports"].join(separator);
    if(path.textContent!==value) {
      path.textContent=value;
      $("copy-status").textContent="";
    }
  }
  async function copyOutputPath() {
    const path=$("output-path"), value=path.textContent;
    if(!value) return;
    try {
      await navigator.clipboard.writeText(value);
      if(path.textContent===value) $("copy-status").textContent=t("copiedPath");
    } catch {
      if(path.textContent!==value) return;
      const range=document.createRange(), selection=window.getSelection();
      range.selectNodeContents(path); selection.removeAllRanges(); selection.addRange(range);
      $("copy-status").textContent=t("selectPath");
    }
  }
  function renderFiles() {
    renderOutputPath();
    const files=currentJob.files||[]; $("exports-summary").textContent=t("filesTemplate",{count:files.length});
    const list=$("export-list"),wasOpen=list.querySelector("details")?.open; list.replaceChildren();
    const supporting=new Set(["raw.mid","quantized.mid","notes.csv","project.json","preview_click.wav","README.txt"]);
    const groups=[
      ["projectFiles",files.filter(file=>!supporting.has(file.name)&&file.kind!=="audio")],
      ["audioFiles",files.filter(file=>["vocals.wav","instrumental.wav"].includes(file.name))],
      ["supportingFiles",files.filter(file=>supporting.has(file.name))]
    ];
    groups.forEach(([key,entries])=>{
      if(!entries.length) return;
      let parent=list;
      if(key==="supportingFiles") { parent=element("details"); parent.open=!!wasOpen; parent.append(element("summary","",t(key))); list.append(parent); }
      else parent.append(element("h4","",t(key)));
      entries.forEach(file=>{
        const item=element("div","export-item"),text=element("div","export-copy");
        text.append(element("strong","",fileTitle(file)),element("small","",file.name+" · "+formatBytes(file.size||0))); item.append(text);
        const url=safeUrl(file.url);
        if(url) { const link=element("button","export-link"); link.type="button"; link.dataset.file=file.name; link.addEventListener("click",()=>saveLyricsOrDownload(file.name)); item.append(link); }
        parent.append(item);
      });
    });
    $("job-warnings").replaceChildren();
    (currentJob.warnings||[]).filter(warning=>!warning.includes("歌词单元未匹配")).forEach(warning=>{
      if(warning.includes("没有提供歌词")||warning.includes("工程名无法写入经典 UST")&&!files.some(file=>file.name.endsWith(".ust"))) return;
      if(warning.includes("经典 UTAU")&&files.some(file=>file.name.endsWith(".ust"))) return;
      if(warning.includes("旧版 VOCALOID")&&files.some(file=>file.name.endsWith(".vsq"))) return;
      const text=warning.includes("工程名无法写入经典 UST")?t("ustTitle"):warning.includes("经典 UTAU")?t("legacyUst"):warning.includes("旧版 VOCALOID")?t("legacyVsq"):warning;
      $("job-warnings").append(element("li","",text));
    });
  }


  function duration() { return Number(currentJob?.summary?.duration_sec||waveformData?.duration_sec||0); }
  const numberInput=value=>Number.isFinite(Number(value))?String(Number(Number(value).toFixed(3))):"";
  function renderPreview() {
    const summary=currentJob.summary||{},start=Number(summary.preview_start_sec||0),seconds=Number(summary.preview_seconds||18);
    $("preview-description").textContent=t("previewTemplate",{start:time(start),end:time(duration()?Math.min(duration(),start+seconds):start+seconds)});
    if(!active(currentJob)) {
      const revision=currentJob.id+":"+(summary.export_revision||currentJob.updated_at),url=safeUrl(currentJob.preview_url||summary.preview_url);
      if(url&&previewRevision!==revision) {
        const source=new URL(url); source.searchParams.set("v",revision); $("preview-player").src=source.href; $("preview-player").load(); previewRevision=revision;
        $("preview-start").value=numberInput(start); $("preview-length").value=String(seconds); if(!$("preview-length").value) $("preview-length").value="18";
        $("custom-bpm").value=numberInput(summary.bpm); $("custom-first-beat").value=numberInput(summary.first_beat_sec); $("result-grid").value=summary.quantize_grid||"1/16";
      }
      if(waveformJobId!==currentJob.id&&waveformLoading!==currentJob.id) loadWaveform(currentJob.id);
    }
    $("preview-start").max=String(Math.max(0,duration()-.01)); $("custom-first-beat").max=String(duration()||999999);
    $("song-duration").textContent=time(duration()); drawWaveform();
  }
  async function loadWaveform(id) {
    waveformLoading=id;
    try { const data=await api(jobUrl(id)+"/waveform"); if(currentJob?.id!==id) return; waveformData=data; waveformJobId=id; renderPreview(); }
    catch(error) { if(currentJob?.id===id) { waveformJobId=id; $("beat-feedback").textContent=error.message; } }
    finally { if(waveformLoading===id) waveformLoading=null; }
  }
  function drawWaveform() {
    const canvas=$("waveform"),width=canvas.clientWidth,height=canvas.clientHeight||90,ratio=window.devicePixelRatio||1; if(!width) return;
    canvas.width=Math.round(width*ratio); canvas.height=height*ratio;
    const context=canvas.getContext("2d"); context.scale(ratio,ratio);
    const total=duration(),start=Number($("preview-start").value||0),seconds=Number($("preview-length").value||18);
    if(total>0) { context.fillStyle="#e4e9ff"; context.fillRect(start/total*width,0,Math.min(seconds,total-start)/total*width,height); }
    const peaks=waveformData?.peaks||[],maximum=Math.max(.15,...peaks);
    peaks.forEach((peak,index)=>{
      const x=index/peaks.length*width,size=Math.max(2,peak/maximum*(height-12));
      context.fillStyle=total&&index/peaks.length*total>=start&&index/peaks.length*total<=start+seconds?"#596bd0":"#bcc6dd";
      context.fillRect(x,(height-size)/2,Math.max(1,width/peaks.length*.75),size);
    });
    if(total&&currentJob) { const position=Number(currentJob.summary?.preview_start_sec||0)+$("preview-player").currentTime; context.fillStyle="#253563"; context.fillRect(position/total*width,0,1.5,height); $("playback-position").textContent=time(position)+" / "+time(total); }
  }
  function renderCandidates() {
    const summary=currentJob.summary||{},names={"原速":"original","半速":"halfCandidate","倍速":"doubleCandidate","自定义":"customCandidate"};
    $("first-beat-time").textContent=t("customTime",{time:number(summary.first_beat_sec,3)});
    $("candidate-buttons").replaceChildren();
    (summary.beat_candidates||[]).forEach((candidate,index)=>{
      const selected=candidate.selected||index===summary.selected_index;
      const button=element("button",selected?"is-selected":"",t(names[candidate.label]||"customCandidate")+" · "+number(candidate.bpm,2));
      button.type="button"; button.dataset.beatAction="candidate"; button.dataset.candidateIndex=String(candidate.index??index); button.setAttribute("aria-pressed",String(selected));
      $("candidate-buttons").append(button);
    });
  }
  async function mutate(payload) {
    if(!currentJob||active(currentJob)||requestBusy) return false;
    const id=currentJob.id;
    notesGeneration++; requestBusy=true; pendingAction=payload.action; renderBusy(); releaseAudio();
    showError("operation-error",""); $("beat-feedback").textContent=t("updating");
    if(payload.action==="lyrics") { delete $("notes-feedback").dataset.error; $("notes-feedback").textContent=t("updating"); }
    try {
      const job=await api(jobUrl(id)+"/beat-adjustment",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({...payload,revision:currentJob.summary.export_revision})});
      if(currentJob?.id!==id) return true;
      currentJob=job; renderJob(); schedulePoll(); return true;
    } catch(error) {
      if(currentJob?.id===id) {
        pendingAction=null; renderPreview(); showError("operation-error",error.message);
        $("beat-feedback").textContent=error.message;
        if(payload.action==="lyrics") { $("notes-feedback").dataset.error="1"; $("notes-feedback").textContent=error.message; }
      }
      return false;
    }
    finally { requestBusy=false; renderBusy(); }
  }
  async function beatAction(button) {
    const action=button.dataset.beatAction,payload={action};
    if(action==="candidate") {
      if(button.getAttribute("aria-pressed")==="true") return;
      payload.index=Number(button.dataset.candidateIndex);
    }
    if(action==="earlier"||action==="later") payload.seconds=BEAT_SHIFT_SECONDS;
    if(action==="first_beat") payload.time_seconds=Number($("preview-player").currentTime.toFixed(3));
    if(action==="quantize") payload.grid=$("result-grid").value;
    if(action==="custom") {
      const bpm=$("custom-bpm").value,first=$("custom-first-beat").value;
      if(!bpm||!first||!Number.isFinite(+bpm)||+bpm<20||+bpm>360||!Number.isFinite(+first)||+first<0) { $("beat-feedback").textContent=t("customBeatInvalid"); return; }
      if(duration()&&+first>duration()) { $("beat-feedback").textContent=t("firstBeatTooLate"); $("custom-first-beat").focus(); return; }
      payload.bpm=+bpm; payload.first_beat_sec=+first;
    }
    await mutate(payload);
  }
  async function updatePreview(start) {
    const text=start===undefined?$("preview-start").value:String(start),value=Number(text);
    if(!text||!Number.isFinite(value)||value<0||value>=duration()) { $("beat-feedback").textContent=t("previewInvalid"); return; }
    await mutate({action:"preview",start_sec:value,seconds:Number($("preview-length").value)});
  }
  function edits() {
    if(!currentJob) return {};
    if(volatileEdits.has(currentJob.id)) return volatileEdits.get(currentJob.id);
    try {
      const value=JSON.parse(storage.get("midimidi-note-edits-"+currentJob.id)||"{}");
      return value&&typeof value==="object"&&!Array.isArray(value)?value:{};
    } catch { return {}; }
  }
  function storeEdits(draft) {
    const key="midimidi-note-edits-"+currentJob.id;
    try {
      if(Object.keys(draft).length) localStorage.setItem(key,JSON.stringify(draft));
      else localStorage.removeItem(key);
      volatileEdits.delete(currentJob.id);
    } catch { volatileEdits.set(currentJob.id,draft); }
  }
  function renderEditStatus() {
    if(!currentJob) return;
    const count=Object.keys(edits()).length, busy=requestBusy||active(currentJob);
    const message=count?t(volatileEdits.has(currentJob.id)?"sessionDraft":"unsavedTemplate",{count}):"";
    $("save-lyrics").textContent=t("saveLyrics")+(count?" ("+count+")":"");
    $("save-lyrics").disabled=!count||busy;
    $("download-all").textContent=t(count?"saveDownload":"downloadAll");
    $("download-previous").hidden=!count;
    showError("export-draft",message);
    document.querySelectorAll(".export-link").forEach(link=>{
      link.textContent=t(count?"saveDownload":"download");
      link.setAttribute("aria-label",link.textContent+" · "+link.dataset.file);
    });
    if(!busy&&!currentJob.last_operation_error&&!$("notes-feedback").dataset.error) {
      if(count||$("notes-feedback").dataset.draft==="true") $("notes-feedback").textContent=message;
      $("notes-feedback").dataset.draft=String(!!count);
    }
  }
  function stopNote() {
    if(!playingNote) return;
    clearInterval(playingNote.timer);
    playingNote.button.textContent=t("listenHere"); playingNote.button.setAttribute("aria-pressed","false");
    $("note-player").pause(); playingNote=null;
  }
  function releaseAudio() {
    stopNote(); previewRevision=null;
    for(const id of ["note-player","preview-player"]) {
      const player=$(id);
      if(player.hasAttribute("src")) { player.pause(); player.removeAttribute("src"); player.load(); }
    }
  }
  async function listenToNote(note,button) {
    if(playingNote?.button===button) { stopNote(); return; }
    stopNote();
    const player=$("note-player"),url=currentJob.files.find(file=>file.name==="vocals.wav")?.url;
    if(!url||!safeUrl(url)) { $("notes-feedback").textContent=t("waitingAudio"); return; }
    $("preview-player").pause();
    const clip={button,start:Math.max(0,note.start_sec-.45),end:Math.min(duration()||Infinity,note.end_sec+.45)};
    playingNote=clip;
    const failed=()=>{ if(playingNote===clip) { stopNote(); $("notes-feedback").textContent=t("waitingAudio"); } };
    try {
      if(player.src!==safeUrl(url)) player.src=safeUrl(url);
      player.currentTime=clip.start;
      button.textContent=t("stopNote"); button.setAttribute("aria-pressed","true");
      clip.timer=setInterval(()=>{
        if(player.currentTime<clip.end&&!player.ended) return;
        if(!$("loop-note").checked) { stopNote(); return; }
        player.currentTime=clip.start;
        if(player.paused) player.play().catch(failed);
      },35);
      await player.play();
    } catch { failed(); }
  }
  const lyricValue=(note,draft)=>Object.hasOwn(draft,note.id)?draft[note.id]:note.lyric||"";
  function renderNotes() {
    if(!notesResult||!currentJob) return;
    stopNote();
    const changes=edits(); $("notes-list").replaceChildren(); $("unmatched-tokens").replaceChildren();
    (notesResult.unmatched_tokens||[]).forEach(token=>$("unmatched-tokens").append(element("span","token-chip",token)));
    if(!notesResult.notes.length) $("notes-list").append(element("p","subtle",t("noNotes")));
    notesResult.notes.forEach(note=>{
      const row=element("div","note-row"),input=element("input"); input.type="text"; input.maxLength=80;
      const label=time(Math.round(note.start_sec*100)/100)+"."+String(Math.round(note.start_sec*100)%100).padStart(2,"0");
      input.value=lyricValue(note,changes); row.classList.toggle("has-edit",Object.hasOwn(changes,note.id));
      input.setAttribute("aria-label",t("lyrics")+" · "+label+" · "+note.pitch_name);
      input.addEventListener("input",()=>{
        const draft=edits(); if(input.value===(note.lyric||"")) delete draft[note.id]; else draft[note.id]=input.value;
        row.classList.toggle("has-edit",Object.hasOwn(draft,note.id));
        storeEdits(draft); $("notes-feedback").textContent=""; delete $("notes-feedback").dataset.error; renderEditStatus();
      });
      const listen=element("button","",t("listenHere")); listen.type="button"; listen.setAttribute("aria-pressed","false");
      listen.addEventListener("click",()=>listenToNote(note,listen));
      row.append(element("time","",label),element("span","note-pitch",note.pitch_name||String(note.pitch_midi)),input,listen); $("notes-list").append(row);
    });
    $("notes-page").textContent=t("pageTemplate",{start:notesResult.total?notesResult.offset+1:0,end:notesResult.offset+notesResult.notes.length,total:notesResult.total});
    renderBusy();
  }
  async function loadNotes(offset=0) {
    if(!currentJob||active(currentJob)) return;
    const id=currentJob.id,generation=++notesGeneration;
    stopNote();
    try {
      if(!notesIndex) {
        const result=await api(jobUrl(id)+"/notes?compact=true");
        if(currentJob?.id!==id||generation!==notesGeneration||active(currentJob)) return;
        notesIndex=result;
      }
      const draft=edits(), query=notesQuery.toLowerCase();
      const matches=notesIndex.notes.filter(note=>lyricValue(note,draft).toLowerCase().includes(query));
      notesOffset=Math.min(offset,Math.floor(Math.max(0,matches.length-1)/20)*20);
      notesResult={...notesIndex,offset:notesOffset,total:matches.length,notes:matches.slice(notesOffset,notesOffset+20)};
      renderNotes();
    } catch(error) { if(currentJob?.id===id&&generation===notesGeneration) $("notes-feedback").textContent=error.message; }
  }

  function applyLanguage(language) {
    uiLanguage=copy[language]?language:"zh-CN"; storage.set("midimidi-language",uiLanguage);
    document.documentElement.lang=uiLanguage; document.title=t("brand")+" · Midimidi";
    const url=new URL(location.href); if(url.searchParams.has("lang")) { url.searchParams.set("lang",uiLanguage); history.replaceState(null,"",url); }
    $("ui-language").value=uiLanguage;
    document.querySelectorAll("[data-i18n]").forEach(node=>node.textContent=t(node.dataset.i18n));
    document.querySelectorAll("[data-i18n-placeholder]").forEach(node=>node.placeholder=t(node.dataset.i18nPlaceholder));
    document.querySelectorAll("[data-i18n-aria-label]").forEach(node=>node.setAttribute("aria-label",t(node.dataset.i18nAriaLabel)));
    renderFileSelection(); renderSubmit(); renderSetup(); renderHistory();
    if(currentJob) { renderJob(); renderNotes(); }
  }
  function selectAudio(file) {
    if(!file) return;
    $("audio-file").value="";
    audioError=!/\.(wav|mp3|flac|ogg|m4a|aac)$/i.test(file.name)?"audioError":!file.size?"emptyFile":file.size>2*1024*1024*1024?"tooLarge":"";
    selectedAudioFile=audioError?null:file;
    $("draft-restored").hidden=true; showError("form-error",""); renderFileSelection(); rememberInput();
  }
  function decodeText(buffer) {
    const bytes=new Uint8Array(buffer);
    if(bytes[0]===0xff&&bytes[1]===0xfe) return new TextDecoder("utf-16le").decode(bytes);
    if(bytes[0]===0xfe&&bytes[1]===0xff) return new TextDecoder("utf-16be").decode(bytes);
    try { return new TextDecoder("utf-8",{fatal:true}).decode(bytes); }
    catch { try { return new TextDecoder("gb18030").decode(bytes); } catch { return new TextDecoder().decode(bytes); } }
  }
  async function submit(event) {
    event.preventDefault(); if(submitting) return;
    if(!selectedAudioFile) { audioError=audioError||"selectSongError"; renderFileSelection(); $("audio-file").focus(); return; }
    const targets=chosenTargets();
    if(!targets.length) { showError("form-error",t("selectFormatError")); return; }
    const data=new FormData(); data.append("audio",selectedAudioFile);
    data.append("lyrics",$("lyrics-text").value); data.append("targets",JSON.stringify(targets));
    data.append("lyric_language",$("lyric-language").value); data.append("quantize_grid",$("initial-grid").value);
    submitting=true; $("job-form").inert=true; renderSubmit(); showError("form-error","");
    try {
      const job=await api("/api/jobs",{method:"POST",body:data}); stopPolling();
      resetResult(); clearInput(); currentJob=job; rememberJob(job.id);
      renderJob(job); schedulePoll(); refreshHistory(); window.scrollTo({top:0,behavior:"smooth"});
    } catch(error) { showError("form-error",error.message); refreshHistory(); }
    finally { submitting=false; $("job-form").inert=false; renderSubmit(); }
  }
  function resetResult() {
    releaseAudio(); notesGeneration++; pendingLyricSave=null; pendingAction=null;
    notesResult=null; notesIndex=null; notesOffset=0; notesQuery=""; notesRevision=null;
    waveformData=null; waveformJobId=null;
    $("note-search").value=""; $("lyric-review").open=false;
    $("notes-list").replaceChildren(); $("unmatched-tokens").replaceChildren();
    $("beat-feedback").textContent=""; $("notes-feedback").textContent=""; delete $("notes-feedback").dataset.error;
    document.querySelectorAll("#result-card details").forEach(details=>details.open=false);
  }
  function newTask() {
    stopPolling(); resetResult(); currentJob=null;
    $("result-card").hidden=true; $("home-view").hidden=false; $("new-task").hidden=true;
    document.querySelector('.page').classList.remove('has-task');
    storage.remove("midimidi-current-job"); const url=new URL(location.href); url.searchParams.delete("job"); history.replaceState(null,"",url);
    showError("app-alert",""); showError("form-error",""); renderFileSelection(); workflow("prepare");
    refreshHistory(); window.scrollTo({top:0,behavior:"instant"});
  }
  async function lifecycle(action) {
    if(!currentJob||requestBusy) return; requestBusy=true; renderBusy(); const id=currentJob.id;
    try {
      const job=await api(jobUrl(id)+"/"+action,{method:"POST"});
      if(currentJob?.id===id) { currentJob=job; renderJob(); schedulePoll(); } refreshHistory();
    } catch(error) { if(currentJob?.id===id) showError("operation-error",error.message); }
    finally { requestBusy=false; renderBusy(); }
  }
  $("audio-file").addEventListener("change",event=>selectAudio(event.target.files[0]));
  $("setup-consent").addEventListener("change",renderSetup);
  $("manage-models").addEventListener("click",()=>setSetupPanel($("model-setup").hidden));
  $("collapse-setup").addEventListener("click",()=>setSetupPanel(false));
  $("model-setup").addEventListener("keydown",event=>{
    if(event.key==="Escape"&&!event.defaultPrevented&&event.target.tagName!=="SELECT") setSetupPanel(false);
  });
  $("setup-start").addEventListener("click",async()=>{
    if(setupBusy || !$("setup-consent").checked) return;
    setupBusy=true; setupPanelOpen=true; renderSetup();
    try { setupState=await api("/api/model-setup",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({accept_game_license:true,device:$("setup-device").value})}); await refreshSetup(); }
    catch(error) { setupState={...setupState,status:"failed",error:error.message}; }
    finally { setupBusy=false; renderSetup(); }
  });
  $("setup-cancel").addEventListener("click",async()=>{
    setupBusy=true; renderSetup();
    try { setupState=await api("/api/model-setup/cancel",{method:"POST"}); await refreshSetup(); }
    catch(error) { setupState={...setupState,error:error.message}; }
    finally { setupBusy=false; renderSetup(); }
  });
  ["dragenter","dragover"].forEach(name=>$("audio-drop").addEventListener(name,event=>{ event.preventDefault(); $("audio-drop").classList.add("is-dragging"); }));
  ["dragleave","drop"].forEach(name=>$("audio-drop").addEventListener(name,event=>{ event.preventDefault(); $("audio-drop").classList.remove("is-dragging"); }));
  $("audio-drop").addEventListener("drop",event=>selectAudio(event.dataTransfer.files[0]));
  $("lyrics-file").addEventListener("change",async event=>{
    const file=event.target.files[0]; if(!file) return; event.target.value="";
    if(!/\.(txt|lrc)$/i.test(file.name)) { showError("form-error",t("lyricTypeError")); return; }
    try { $("lyrics-text").value=decodeText(await file.arrayBuffer()); selectedLyricsName=file.name; renderFileSelection(); rememberInput(); showError("form-error",""); }
    catch(error) { showError("form-error",error.message); }
  });
  $("lyrics-text").addEventListener("input",()=>{ renderFileSelection(); rememberInput(); });
  $("job-form").addEventListener("change",()=>{ renderFileSelection(); rememberInput(); });
  $("job-form").addEventListener("submit",submit);
  $("ui-language").addEventListener("change",event=>applyLanguage(event.target.value));
  $("new-task").addEventListener("click",()=>newTask());
  $("refresh-history").addEventListener("click",()=>{ refreshHistory(); checkHealth(); });
  $("toggle-history").addEventListener("click",()=>{
    const button=$("toggle-history"), content=$("history-content");
    content.hidden=!content.hidden;
    button.setAttribute("aria-expanded",String(!content.hidden));
    button.dataset.i18n=content.hidden?"expand":"collapse";
    button.textContent=t(button.dataset.i18n);
    $("refresh-history").hidden=content.hidden;
    if(!content.hidden&&Date.now()-historyFetched>10000) refreshHistory();
  });
  $("more-history").addEventListener("click",()=>{
    allHistory=!allHistory; renderHistory();
    if(!allHistory) $("more-history").scrollIntoView({block:"nearest"});
  });
  $("copy-path").addEventListener("click",copyOutputPath);
  $("output-location").addEventListener("toggle",()=>{ $("copy-status").textContent=""; });
  $("cancel-job").addEventListener("click",()=>lifecycle("cancel"));
  $("retry-job").addEventListener("click",()=>lifecycle("retry"));
  $("beat-controls").addEventListener("click",event=>{ const button=event.target.closest("[data-beat-action]"); if(button) beatAction(button); });
  $("apply-preview").addEventListener("click",()=>updatePreview());
  $("preview-start").addEventListener("input",drawWaveform); $("preview-length").addEventListener("change",drawWaveform);
  $("waveform").addEventListener("click",event=>{
    if(!currentJob||active(currentJob)||requestBusy||!duration()) return;
    const rect=event.currentTarget.getBoundingClientRect(),value=(event.clientX-rect.left)/rect.width*duration();
    $("preview-start").value=Math.max(0,Math.min(Math.floor((duration()-.01)*10)/10,value)).toFixed(1); drawWaveform(); $("apply-preview").focus();
  });
  $("preview-player").addEventListener("timeupdate",()=>{ $("playback-position").textContent=time(($("preview-player").currentTime||0)+(currentJob?.summary?.preview_start_sec||0)); drawWaveform(); });
  $("preview-player").addEventListener("error",()=>{ if($("preview-player").getAttribute("src")) $("beat-feedback").textContent=t("waitingAudio"); });
  if(window.ResizeObserver) new ResizeObserver(drawWaveform).observe($("waveform"));
  function showSection(section, focusTarget=section) {
    focusTarget.focus({preventScroll:true});
    section.scrollIntoView({behavior:matchMedia("(prefers-reduced-motion: reduce)").matches?"instant":"smooth",block:"start"});
  }
  for(const id of ["review-lyrics","edit-notes"]) $(id).addEventListener("click",()=>{
    const panel=$("lyric-review"); panel.open=true;
    showSection(panel,panel.querySelector("summary"));
  });
  $("jump-exports").addEventListener("click",()=>showSection($("exports-panel")));
  $("lyric-review").addEventListener("toggle",()=>{ if($("lyric-review").open) loadNotes(notesOffset); else stopNote(); });
  $("note-search-form").addEventListener("submit",event=>{ event.preventDefault(); notesQuery=$("note-search").value.trim(); loadNotes(0); });
  async function turnNotes(delta) {
    await loadNotes(Math.max(0,notesOffset+delta));
    const first=$("notes-list").querySelector("input");
    if(first) showSection($("notes-list"),first);
  }
  $("notes-prev").addEventListener("click",()=>turnNotes(-20));
  $("notes-next").addEventListener("click",()=>turnNotes(20));
  $("save-lyrics").addEventListener("click",()=>saveLyricsOrDownload());
  $("download-all").addEventListener("click",()=>saveLyricsOrDownload("*"));
  $("download-previous").addEventListener("click",()=>download("*"));
  $("format-choices").addEventListener("change",renderBusy);
  $("export-more").addEventListener("click",()=>{
    const targets=Array.from($("format-choices").querySelectorAll(":checked"),box=>box.value);
    if(targets.length) mutate({action:"targets",targets});
  });
  $("replace-file").addEventListener("click",replaceFile);
  $("read-again").addEventListener("click",()=>openJob(currentJob.id));
  $("preview-player").addEventListener("play",stopNote);
  $("note-search").addEventListener("input",()=>{ if(!$("note-search").value) { notesQuery=""; loadNotes(0); } });
  document.querySelector(".brand").addEventListener("click",event=>{
    if(!event.ctrlKey&&!event.metaKey&&!event.shiftKey) { event.preventDefault(); newTask(); }
  });
  window.addEventListener("storage",event=>{
    if(currentJob&&event.key==="midimidi-note-edits-"+currentJob.id) {
      renderEditStatus();
      if($("lyric-review").open&&!$("notes-list").contains(document.activeElement)) loadNotes(notesOffset);
    }
  });
  try { restoreInput(JSON.parse(sessionStorage.getItem(inputKey))); } catch { /* No session draft. */ }
  window.addEventListener("beforeunload",stopPolling);
  setInterval(()=>{ renderElapsed(); if(!$("home-view").hidden&&!$("history-content").hidden&&!document.hidden&&Date.now()-historyFetched>10000) refreshHistory(); },1000);
  applyLanguage(uiLanguage); checkHealth(); refreshSetup(); refreshHistory();
  const restoredId=new URL(location.href).searchParams.get("job")||storage.get("midimidi-current-job");
  if(restoredId) openJob(restoredId);
})();
