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
      exportTo: "导出到", multiTarget: "可同时选择多个目标软件", formatsCount: "9 组格式", midiDesc: "通用音符与歌词", moreFormats: "更多格式", cevioDesc: "歌声工程", singingProject: "歌声工程", scoreExchange: "乐谱交换格式",
      start: "开始转换", submitting: "正在提交", timeHint: "耗时取决于歌曲长度与电脑性能，请保持页面开启。", processCenter: "处理中心", taskResult: "任务结果", waiting: "等待开始", resultsHere: "结果会在这里出现", resultsExplain: "提交歌曲后，可以查看实时进度、试听人声与节拍，并下载全部工程文件。",
      stepSeparate: "拆分人声与伴奏", stepMelody: "识别旋律和节拍", stepExport: "对齐歌词并导出", preparing: "正在准备任务", submitted: "任务已经提交。", summary: "识别摘要", tempo: "速度", melody: "旋律", notesUnit: "个音符", waitingRecognize: "等待识别",
      previewTitle: "人声与节拍试听", previewDesc: "从首个人声附近开始，确认旋律与节拍是否贴合。", beatPlan: "节拍方案", quickAdjust: "快速调整", customBeat: "精确设置", firstBeatSeconds: "首拍（原曲秒）", applyCustomBeat: "应用并重新导出", half: "慢一倍", double: "快一倍", earlier: "整体提前", later: "整体延后", setFirstBeat: "将当前播放位置设为第一拍",
      exports: "导出文件", downloadsLater: "文件生成后可逐项下载。", downloadAll: "下载全部", noFiles: "暂时还没有可下载文件", logs: "处理日志", copyOnIssue: "遇到问题时可复制", logsHere: "任务日志将在这里显示。", footer: "在本机完成从歌曲到演唱工程的转换",
      idle: "等待开始", queued: "等待处理", running: "处理中", completed: "已完成", failed: "处理失败", submitFailed: "提交失败", creating: "正在创建任务", filesGenerating: "文件正在生成……", generated: "已生成", download: "下载", noFileList: "任务已完成，但没有返回文件列表", allGenerated: "全部文件已经生成。", processing: "任务正在处理。",
      selectSongError: "请先选择一首歌曲。", selectFormatError: "请至少选择一种目标格式。", audioError: "请选择 MP3、WAV、FLAC、M4A 等常见音频文件。", lyricTypeError: "歌词文件仅支持 TXT 或 LRC。", serviceNoId: "服务没有返回任务编号。", couldNotStart: "无法开始任务", waitingAudio: "请先等待试听音频生成。", applyingBeat: "正在应用调整并重新导出……", adjustmentSent: "调整已提交，导出文件会自动更新。", customBeatInvalid: "请输入 20–360 之间的 BPM，以及不小于 0 的首拍秒数。", adjustmentFailed: "调整失败"
    },
    ja: {
      brand: "ボーカル工房", localOnly: "ファイルは端末内だけで処理", uiLanguage: "表示言語", eyebrow: "ローカル・ワンクリック処理",
      headline: "1曲から、編集できる歌声プロジェクトへ", lead: "楽曲と歌詞を読み込み、出力先を選ぶだけ。ボーカル分離、メロディ認識、歌詞同期、形式変換まで自動で行います。",
      newTask: "新規タスク", prepareSong: "楽曲を準備", songFile: "楽曲ファイル", required: "必須", chooseSong: "楽曲を選択またはドロップ", audioTypes: "MP3・WAV・FLAC・M4A など", browse: "選択",
      lyrics: "歌詞", lyricLanguage: "歌詞言語", languageAuto: "自動判定", readLyrics: "TXT / LRC を読込", pasteAlso: "直接貼り付けも可能", lyricsPlaceholder: "歌詞を貼り付けるか、TXT / LRC ファイルを読み込んでください…", lrcOkay: "LRCタグ対応・中日英の歌詞に対応",
      exportTo: "出力先", multiTarget: "複数の形式を同時選択できます", formatsCount: "9形式", midiDesc: "汎用ノートと歌詞", moreFormats: "その他の形式", cevioDesc: "歌声プロジェクト", singingProject: "歌声プロジェクト", scoreExchange: "楽譜交換形式",
      start: "変換を開始", submitting: "送信中", timeHint: "所要時間は曲の長さとPC性能によります。ページを開いたままにしてください。", processCenter: "処理センター", taskResult: "タスク結果", waiting: "開始待ち", resultsHere: "結果はここに表示されます", resultsExplain: "送信後、進捗確認・試聴・プロジェクト一括ダウンロードができます。",
      stepSeparate: "ボーカルと伴奏を分離", stepMelody: "メロディと拍を認識", stepExport: "歌詞を同期して出力", preparing: "準備しています", submitted: "タスクを送信しました。", summary: "認識概要", tempo: "テンポ", melody: "メロディ", notesUnit: "ノート", waitingRecognize: "認識待ち",
      previewTitle: "ボーカルと拍の試聴", previewDesc: "最初の歌声付近から、メロディと拍を確認します。", beatPlan: "拍候補", quickAdjust: "クイック調整", customBeat: "数値で設定", firstBeatSeconds: "原曲の第1拍（秒）", applyCustomBeat: "適用して再出力", half: "半分", double: "2倍", earlier: "前へ", later: "後ろへ", setFirstBeat: "現在位置を第1拍に設定",
      exports: "出力ファイル", downloadsLater: "生成後に個別ダウンロードできます。", downloadAll: "すべて保存", noFiles: "ダウンロード可能なファイルはまだありません", logs: "処理ログ", copyOnIssue: "問題発生時にコピー", logsHere: "ログはここに表示されます。", footer: "楽曲から歌声プロジェクトまでローカルで変換",
      idle: "開始待ち", queued: "処理待ち", running: "処理中", completed: "完了", failed: "失敗", submitFailed: "送信失敗", creating: "タスクを作成中", filesGenerating: "ファイルを生成中…", generated: "生成済み", download: "保存", noFileList: "完了しましたがファイル一覧がありません", allGenerated: "すべてのファイルを生成しました。", processing: "処理中です。",
      selectSongError: "先に楽曲を選択してください。", selectFormatError: "出力形式を1つ以上選択してください。", audioError: "対応する音声ファイルを選択してください。", lyricTypeError: "歌詞ファイルは TXT / LRC のみ対応です。", serviceNoId: "タスクIDが返されませんでした。", couldNotStart: "タスクを開始できません", waitingAudio: "試聴音声の生成をお待ちください。", applyingBeat: "調整を適用して再出力しています…", adjustmentSent: "調整を送信しました。出力は自動更新されます。", customBeatInvalid: "BPM は20〜360、第1拍は0秒以上で入力してください。", adjustmentFailed: "調整に失敗しました"
    },
    en: {
      brand: "Vocal Workshop", localOnly: "Files stay on this computer", uiLanguage: "Interface language", eyebrow: "One-click local workflow",
      headline: "Turn a song into an editable vocal project", lead: "Import a song and its lyrics, then choose your target apps. Vocal separation, melody recognition, lyric alignment, and conversion run automatically.",
      newTask: "New task", prepareSong: "Prepare your song", songFile: "Song file", required: "Required", chooseSong: "Choose or drop a song", audioTypes: "MP3, WAV, FLAC, M4A, and more", browse: "Browse",
      lyrics: "Lyrics", lyricLanguage: "Lyric language", languageAuto: "Auto detect", readLyrics: "Read TXT / LRC", pasteAlso: "Or paste directly", lyricsPlaceholder: "Paste the full lyrics here, or load a TXT / LRC file above…", lrcOkay: "LRC timestamps are supported; Chinese, Japanese, and English",
      exportTo: "Export to", multiTarget: "Choose multiple target apps", formatsCount: "9 format groups", midiDesc: "Universal notes and lyrics", moreFormats: "More formats", cevioDesc: "Vocal project", singingProject: "Vocal project", scoreExchange: "Score interchange",
      start: "Start conversion", submitting: "Submitting", timeHint: "Processing time depends on song length and computer performance. Keep this page open.", processCenter: "Processing center", taskResult: "Task result", waiting: "Waiting", resultsHere: "Your results will appear here", resultsExplain: "After submission, track live progress, preview vocals and beats, and download every project file.",
      stepSeparate: "Separate vocals and backing", stepMelody: "Detect melody and beats", stepExport: "Align lyrics and export", preparing: "Preparing task", submitted: "Task submitted.", summary: "Recognition summary", tempo: "Tempo", melody: "Melody", notesUnit: "notes", waitingRecognize: "Waiting",
      previewTitle: "Vocal and beat preview", previewDesc: "Starts near the first vocal so you can verify melody and beat alignment.", beatPlan: "Beat option", quickAdjust: "Quick adjust", customBeat: "Precise values", firstBeatSeconds: "First beat in song (sec)", applyCustomBeat: "Apply and re-export", half: "Half speed", double: "Double speed", earlier: "Shift earlier", later: "Shift later", setFirstBeat: "Set current position as first beat",
      exports: "Export files", downloadsLater: "Download files individually when ready.", downloadAll: "Download all", noFiles: "No downloadable files yet", logs: "Processing log", copyOnIssue: "Copy when troubleshooting", logsHere: "Task logs will appear here.", footer: "Convert songs to vocal projects entirely on this computer",
      idle: "Waiting", queued: "Queued", running: "Processing", completed: "Complete", failed: "Failed", submitFailed: "Submission failed", creating: "Creating task", filesGenerating: "Generating files…", generated: "Generated", download: "Download", noFileList: "Task completed without a file list", allGenerated: "All files have been generated.", processing: "The task is processing.",
      selectSongError: "Choose a song first.", selectFormatError: "Choose at least one target format.", audioError: "Choose a supported MP3, WAV, FLAC, M4A, AAC, or OGG file.", lyricTypeError: "Lyrics files must be TXT or LRC.", serviceNoId: "The service did not return a task ID.", couldNotStart: "Could not start task", waitingAudio: "Wait for the preview audio to be generated.", applyingBeat: "Applying the adjustment and re-exporting…", adjustmentSent: "Adjustment submitted. Export files will refresh automatically.", customBeatInvalid: "Enter a BPM from 20 to 360 and a first-beat time of 0 seconds or later.", adjustmentFailed: "Adjustment failed"
    }
  };



  const translations = {
    workflowLabel:["处理步骤","Processing steps","処理手順"],setupProgressLabel:["模型下载进度","Model download progress","モデルのダウンロード進捗"],taskProgressLabel:["任务进度","Task progress","タスクの進捗"],
    workspaceTitle:["从歌曲，到演唱工程","From song to vocal project","楽曲から、歌声プロジェクトへ"],
    importSong:["导入歌曲","Import a song","楽曲を読み込む"],lyricsOptional:["歌词可选","Lyrics are optional","歌詞は任意"],
    processingStep:["自动处理","Process","自動処理"],reviewStep:["校对与下载","Review & download","確認・保存"],
    recentTasks:["最近任务","Recent tasks","最近のタスク"],refresh:["刷新","Refresh","更新"],showMore:["显示更多","Show more","もっと表示"],
    historyEmpty:["还没有任务。转换后可以随时从这里继续。","Your conversions will be available here.","変換後はここから再開できます。"],
    historyError:["暂时无法读取历史任务。","Could not load recent tasks.","履歴を読み込めませんでした。"],
    whatYouGet:["你会得到","What you get","生成されるもの"],getStems:["独立的人声与伴奏","Separate vocals and instrumental","ボーカルと伴奏の別トラック"],
    getProject:["可继续编辑的旋律与歌词","Editable melody and lyrics","編集できるメロディと歌詞"],getPreview:["可试听、可纠正的节拍","A beat grid you can hear and correct","試聴・修正できる拍グリッド"],
    draftHint:["自动结果是工程初稿，导入目标软件后仍建议校对。","The output is an editable draft. Review it in your target app.","自動生成は編集用の下書きです。出力先アプリでも確認してください。"],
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
    setupEyebrow:["只需准备一次","One-time setup","初回のみの準備"],setupTitle:["下载模型，开始创作","Get the models. Start creating.","モデルを準備して創作を始める"],
    setupIntro:["程序会自动准备所需环境和模型，无需寻找文件或配置目录。之后在本机处理歌曲。","The app prepares its runtime and models automatically. No files or folders to configure; songs are processed locally.","環境とモデルを自動で準備します。ファイルやフォルダーの設定は不要で、楽曲は端末内で処理されます。"],
    setupSeparation:["人声分离","Vocal separation","ボーカル分離"],setupGame:["旋律识别","Melody recognition","メロディ認識"],setupAlignment:["歌词对齐","Lyric alignment","歌詞の同期"],
    setupDiskHint:["运行环境还需额外下载数 GB。文件保存在程序所在目录，升级时可继续使用。","The runtime requires several additional GB. Files stay in the app folder and can be reused after updates.","実行環境には追加で数 GB が必要です。ファイルはアプリのフォルダーに保存され、更新後も利用できます。"],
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
    supportingFiles:["其他文件与诊断","Other files & diagnostics","その他・診断"],copiedResult:["已保留上一版结果：","Previous result preserved: ","前の結果を保持しました："],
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
  let pollTimer = null, pollGeneration = 0, historyJobs = [], allHistory = false, historyFetched = 0;
  let waveformData = null, waveformJobId = null, waveformLoading = null, previewRevision = null;
  let notesResult = null, notesOffset = 0, notesQuery = "", notesGeneration = 0, notesRevision = null, pendingLyricSave = null;
  let setupState = {status:"idle",phase:"runtime"}, setupTimer = null, setupBusy = false, setupPanelOpen = false;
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


  function renderFileSelection() {
    $("audio-file-title").textContent=selectedAudioFile?selectedAudioFile.name:t("chooseSong");
    $("audio-file-meta").textContent=selectedAudioFile?selectedAudioFile.name.split(".").pop().toUpperCase()+" · "+formatBytes(selectedAudioFile.size):"MP3 / WAV / FLAC / M4A / AAC / OGG";
    $("audio-drop").classList.toggle("has-file",!!selectedAudioFile);
    $("lyrics-file-name").textContent=selectedLyricsName; $("lyrics-file-name").title=selectedLyricsName;
    const value=$("lyrics-text").value, lines=value.split(/\r?\n/).filter(line=>line.trim()).length;
    $("lyrics-count").textContent=value.replace(/\s/g,"").length+" "+t("chars")+(lines?" · "+lines+" "+t("lines"):"");
    const more=document.querySelectorAll(".format-more input:checked").length;
    $("extra-target-count").textContent=more?"+"+more:"";
  }
  function renderSubmit() {
    $("submit-button").disabled=submitting||!health?.product_ready||["running","cancelling"].includes(setupState.status);
    $("submit-button").querySelector(".primary-button-label").textContent=t(submitting?"uploading":"start");
    $("environment-status").textContent=t(health===null?"checking":health.offline?"offline":health.product_ready?"ready":"notReady");
    $("environment-status").classList.toggle("is-ready",!!health?.product_ready);
  }
  async function checkHealth() {
    try { health=await api("/api/health"); $("output-path").textContent=health.output_root||""; showError("app-alert",""); }
    catch { health={offline:true}; showError("app-alert",t("offline")); }
    renderSubmit(); renderSetup();
  }
  function renderSetup() {
    renderSubmit();
    const running=["running","cancelling"].includes(setupState.status);
    $("model-setup").hidden=!!health?.offline || (!!health?.product_ready && !running && !setupPanelOpen);
    $("manage-models").disabled=!health || !!health.offline;
    $("manage-models").setAttribute("aria-expanded", String(!$("model-setup").hidden));
    $("setup-start").disabled=running || setupBusy || !!setupState.restart_required || !$("setup-consent").checked;
    $("setup-start").textContent=t(["failed","cancelled"].includes(setupState.status)?"setupRetry":"setupStart");
    $("setup-cancel").hidden=!running; $("setup-cancel").disabled=setupState.status==="cancelling" || setupBusy;
    $("setup-device").disabled=running; $("setup-consent").disabled=running;
    $("setup-progress-panel").hidden=setupState.status==="idle";
    const labels={runtime:"setupRuntime",separation:"setupSeparation",game:"setupGame",alignment:"setupAlignment",verify:"setupVerify"};
    let label=t(setupState.status==="completed"?"setupDone":setupState.status==="failed"?"setupFailed":setupState.status==="cancelled"?"setupCancelled":setupState.status==="cancelling"?"cancelling":labels[setupState.phase]||"setupRuntime");
    if(setupState.restart_required) label=t("setupRestart");
    const progress=setupState.progress;
    if(running && progress?.total>0) { const percent=Math.min(100,progress.done/progress.total*100); $("setup-progress").value=percent; label+=" · "+number(percent,0)+"% · "+formatBytes(progress.done)+" / "+formatBytes(progress.total); }
    else if(running) $("setup-progress").removeAttribute("value"); else $("setup-progress").value=setupState.status==="completed"?100:0;
    $("setup-status").textContent=label; $("setup-log").textContent=setupState.log||"";
    showError("setup-error",setupState.error||"");
  }
  async function refreshSetup() {
    clearTimeout(setupTimer);
    try { const previous=setupState.status; setupState=await api("/api/model-setup"); if(previous!==setupState.status && ["failed","cancelled"].includes(setupState.status)) setupPanelOpen=true; if(setupState.status==="completed") setupPanelOpen=false; renderSetup(); if(previous!==setupState.status) await checkHealth(); }
    catch { /* The health indicator handles a stopped local service. */ }
    if(["running","cancelling"].includes(setupState.status)) setupTimer=setTimeout(refreshSetup,1500);
  }
  function renderHistory() {
    $("history-list").replaceChildren(); $("history-empty").textContent=historyJobs.length?"":t("historyEmpty"); $("history-empty").hidden=!!historyJobs.length;
    $("more-history").hidden=allHistory||historyJobs.length<=5;
    historyJobs.slice(0,allHistory?30:5).forEach(job=>{
      const item=element("li"), button=element("button","history-item"); button.type="button";
      button.append(element("strong","",job.title),element("small","",new Date(job.created_at).toLocaleString(uiLanguage,{month:"short",day:"numeric",hour:"2-digit",minute:"2-digit"})),element("span","history-status",t(job.status)));
      button.addEventListener("click",()=>openJob(job.id)); item.append(button); $("history-list").append(item);
    });
  }
  async function refreshHistory() {
    historyFetched=Date.now();
    try { const data=await api("/api/jobs"); historyJobs=data.jobs||[]; renderHistory(); }
    catch { $("history-empty").hidden=false; $("history-empty").textContent=t("historyError"); }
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
        if(error.status===404) { newTask(false); showError("app-alert",t("refreshMissing")); return; }
        $("job-message").textContent=t("retryConnection"); pollTimer=setTimeout(schedulePoll,RETRY_INTERVAL_MS);
      }
    },POLL_INTERVAL_MS);
  }
  async function openJob(id) {
    stopPolling(); const generation=pollGeneration; showError("app-alert","");
    try {
      const job=await api(jobUrl(id)); if(generation!==pollGeneration) return;
      currentJob=job; notesResult=null; notesRevision=null; notesOffset=0; notesQuery=""; $("note-search").value="";
      waveformData=null; waveformJobId=null; previewRevision=null;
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
    const busy=requestBusy||active(currentJob);
    document.querySelectorAll(".editing-column button, .editing-column input, .editing-column select").forEach(node=>node.disabled=busy);
    $("download-all").disabled=requestBusy||active(currentJob)||!currentJob?.files?.length;
    $("cancel-job").disabled=requestBusy||currentJob?.status==="cancelling"; $("retry-job").disabled=requestBusy;
    if(!busy && notesResult) { $("notes-prev").disabled=notesResult.offset===0; $("notes-next").disabled=notesResult.offset+notesResult.notes.length>=notesResult.total; }
    renderEditStatus();
  }
  function renderJob() {
    if(!currentJob) return;
    const job=currentJob,summary=job.summary||{},busy=active(job);
    document.querySelector('.page').classList.add('has-task');
    document.querySelector('.progress-panel').classList.toggle('is-complete',job.status==='completed');
    $("home-view").hidden=true; $("result-card").hidden=false; $("new-task").hidden=false; workflow(busy?"process":"result");
    $("song-summary").textContent=job.source_name||job.title;
    $("status-badge").textContent=t(job.status); $("status-badge").dataset.status=job.status; $("progress-stage").textContent=stageText(job);
    const progress=job.status==="completed"?100:Math.max(0,Math.min(100,Number(job.progress)||0));
    $("progress-percent").textContent=progress+"%"; $("progress-bar").style.width=progress+"%"; $("progress-track").setAttribute("aria-valuenow",String(progress));
    const hint=job.status==="cancelling"?"cancellingHint":job.status==="queued"?"queueHint":busy?(job.operation==="adjustment"?"adjustingHint":"processingHint"):job.status==="completed"?"finishedHint":job.status==="cancelled"?"cancelledHint":"restoredHint";
    $("job-message").textContent=job.status==="failed"?(job.error||t("failed")):t(hint);
    $("cancel-job").hidden=!busy; $("retry-job").hidden=!["failed","cancelled","interrupted"].includes(job.status);
    showError("operation-error",job.last_operation_error?t("copiedResult")+job.last_operation_error:"");
    $("job-id-label").textContent=job.id; $("job-id-label").title=job.id;
    $("job-log").textContent=[job.log_text||"",...(job.warnings||[]),job.error||""].filter(Boolean).join("\n");
    const hasResult=!!summary.note_count&&(job.files||[]).length>0; $("result-content").hidden=!hasResult;
    if(hasResult) {
      $("metric-bpm").textContent=number(summary.bpm,2); $("metric-notes").textContent=number(summary.note_count,0);
      $("metric-lyrics").textContent=summary.lyric_token_count?number(summary.lyric_token_count,0):"—";
      $("metric-lyrics-detail").textContent=summary.lyric_token_count?t("matched")+" "+number(summary.matched_lyrics??summary.lyric_filled_count,0)+" · "+t("unmatched")+" "+number(summary.unmatched_lyrics??summary.unmatched_lyric_count??0,0):t("noLyrics");
      const unmatched=Number(summary.unmatched_lyrics??summary.unmatched_lyric_count??0);
      $("quality-notice").hidden=unmatched===0; $("quality-text").textContent=t("qualityTemplate",{count:unmatched}); $("lyric-review-count").textContent=unmatched?unmatched+" "+t("unmatched"):"";
      renderFiles(); renderPreview(); renderCandidates();
      if(pendingLyricSave?.id===job.id&&!busy) {
        if(!job.last_operation_error&&summary.export_revision!==pendingLyricSave.revision) { storage.remove("midimidi-note-edits-"+job.id); $("notes-feedback").textContent=t("savedEdits"); }
        pendingLyricSave=null;
      }
      const revision=job.id+":"+(summary.export_revision||job.updated_at);
      if(!busy&&$("lyric-review").open&&notesRevision!==revision) { notesRevision=revision; loadNotes(notesOffset); }
    }
    renderElapsed(); renderBusy();
  }
  function renderElapsed() {
    if(!currentJob||!active(currentJob)) { $("job-elapsed").textContent=""; return; }
    $("job-elapsed").textContent=t("elapsed")+" "+time((Date.now()-Date.parse(currentJob.operation_started_at||currentJob.created_at))/1000);
  }
  function fileTitle(file) {
    const names={"instrumental.wav":"instrumental","vocals.wav":"vocals","lyric.mid":"lyricMidi","raw.mid":"rawMidi","quantized.mid":"quantizedMidi","notes.csv":"notesCsv","project.json":"projectJson","preview_click.wav":"previewFile","README.txt":"readmeFile"};
    const apps={ustx:"OpenUtau",ust:"UTAU",vpr:"VOCALOID",vsqx:"VOCALOID",vsq:"VOCALOID",svp:"Synthesizer V",s5p:"Synthesizer V",ccs:"CeVIO",dv:"DeepVocal",tssln:"VoiSona",ufdata:"ACE Studio",musicxml:"MusicXML"};
    const ext=file.name.split(".").pop().toLowerCase(); return names[file.name]?t(names[file.name]):apps[ext]?apps[ext]+" · "+ext.toUpperCase():file.name;
  }
  function renderFiles() {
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
        if(url) { const link=element("a","export-link",t("download")); link.href=url; link.download=file.name; item.append(link); }
        parent.append(item);
      });
    });
    $("job-warnings").replaceChildren();
    (currentJob.warnings||[]).filter(warning=>!warning.includes("歌词单元未匹配")).forEach(warning=>{
      const text=warning.includes("经典 UTAU")?t("legacyUst"):warning.includes("旧版 VOCALOID")?t("legacyVsq"):warning;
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
    const canvas=$("waveform"),width=canvas.clientWidth,height=112,ratio=window.devicePixelRatio||1; if(!width) return;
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
    const id=currentJob.id; requestBusy=true; renderBusy(); $("preview-player").pause(); $("beat-feedback").textContent=t("applyingBeat");
    try {
      const job=await api(jobUrl(id)+"/beat-adjustment",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
      if(currentJob?.id!==id) return true;
      currentJob=job; renderJob(); $("beat-feedback").textContent=t("adjustmentSent"); schedulePoll(); return true;
    } catch(error) { if(currentJob?.id===id) $("beat-feedback").textContent=t("adjustmentFailed")+"： "+error.message; return false; }
    finally { requestBusy=false; renderBusy(); }
  }
  async function beatAction(button) {
    const action=button.dataset.beatAction,payload={action};
    if(action==="candidate") payload.index=Number(button.dataset.candidateIndex);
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
    try { const value=JSON.parse(storage.get("midimidi-note-edits-"+currentJob.id)||"{}"); return value&&typeof value==="object"&&!Array.isArray(value)?value:{}; } catch { return {}; }
  }
  function renderEditStatus() {
    const count=Object.keys(edits()).length;
    $("save-lyrics").textContent=t("saveLyrics")+(count?" ("+count+")":""); $("save-lyrics").disabled=!count||requestBusy||active(currentJob);
    if(count) $("notes-feedback").textContent=t("unsavedTemplate",{count});
  }
  function renderNotes() {
    if(!notesResult||!currentJob) return;
    const changes=edits(); $("notes-list").replaceChildren(); $("unmatched-tokens").replaceChildren();
    (notesResult.unmatched_tokens||[]).forEach(token=>$("unmatched-tokens").append(element("span","token-chip",token)));
    if(!notesResult.notes.length) $("notes-list").append(element("p","subtle",t("noNotes")));
    notesResult.notes.forEach(note=>{
      const row=element("div","note-row"),input=element("input"); input.type="text"; input.maxLength=80;
      input.value=Object.hasOwn(changes,note.id)?changes[note.id]:note.lyric;
      input.setAttribute("aria-label",t("lyrics")+" · "+time(note.start_sec)+" · "+note.pitch_name);
      input.addEventListener("input",()=>{
        const draft=edits(); if(input.value===note.lyric) delete draft[note.id]; else draft[note.id]=input.value;
        storage.set("midimidi-note-edits-"+currentJob.id,JSON.stringify(draft)); $("notes-feedback").textContent=""; renderEditStatus();
      });
      const listen=element("button","",t("listenHere")); listen.type="button";
      listen.addEventListener("click",async()=>{ await updatePreview(Math.max(0,note.start_sec-2)); $("preview-section").scrollIntoView({behavior:"smooth",block:"start"}); });
      row.append(element("time","",time(note.start_sec)),element("span","note-pitch",note.pitch_name||String(note.pitch_midi)),input,listen); $("notes-list").append(row);
    });
    $("notes-page").textContent=t("pageTemplate",{start:notesResult.total?notesResult.offset+1:0,end:notesResult.offset+notesResult.notes.length,total:notesResult.total});
    $("notes-prev").disabled=notesResult.offset===0; $("notes-next").disabled=notesResult.offset+notesResult.notes.length>=notesResult.total; renderEditStatus();
  }
  async function loadNotes(offset=0) {
    if(!currentJob||active(currentJob)) return;
    const id=currentJob.id,generation=++notesGeneration;
    try { const result=await api(jobUrl(id)+"/notes?offset="+offset+"&limit=20&q="+encodeURIComponent(notesQuery));
      if(currentJob?.id!==id||generation!==notesGeneration) return; notesResult=result; notesOffset=result.offset; renderNotes(); renderBusy();
    } catch(error) { if(currentJob?.id===id) $("notes-feedback").textContent=error.message; }
  }


  function applyLanguage(language) {
    uiLanguage=copy[language]?language:"zh-CN"; storage.set("midimidi-language",uiLanguage);
    document.documentElement.lang=uiLanguage; document.title=t("brand")+" · Midimidi";
    $("ui-language").value=uiLanguage;
    document.querySelectorAll("[data-i18n]").forEach(node=>node.textContent=t(node.dataset.i18n));
    document.querySelectorAll("[data-i18n-placeholder]").forEach(node=>node.placeholder=t(node.dataset.i18nPlaceholder));
    document.querySelectorAll("[data-i18n-aria-label]").forEach(node=>node.setAttribute("aria-label",t(node.dataset.i18nAriaLabel)));
    renderFileSelection(); renderSubmit(); renderSetup(); renderHistory();
    if(currentJob) { renderJob(currentJob); renderNotes(); }
  }
  function selectAudio(file) {
    if(!file) return;
    if(!/\.(wav|mp3|flac|ogg|m4a|aac)$/i.test(file.name)) { showError("form-error",t("audioError")); return; }
    if(file.size>2*1024*1024*1024) { showError("form-error",t("tooLarge")); return; }
    selectedAudioFile=file; showError("form-error",""); renderFileSelection();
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
    if(!selectedAudioFile) { showError("form-error",t("selectSongError")); $("audio-drop").focus(); return; }
    const targets=Array.from(document.querySelectorAll('input[name="targets"]:checked')).map(input=>input.value);
    if(!targets.length) { showError("form-error",t("selectFormatError")); return; }
    const data=new FormData(); data.append("audio",selectedAudioFile);
    data.append("lyrics",$("lyrics-text").value); data.append("targets",JSON.stringify(targets));
    data.append("lyric_language",$("lyric-language").value); data.append("quantize_grid",$("initial-grid").value);
    submitting=true; renderSubmit(); showError("form-error","");
    try {
      const job=await api("/api/jobs",{method:"POST",body:data}); stopPolling();
      currentJob=job; previewRevision=null; waveformData=null; waveformJobId=null; notesResult=null; notesRevision=null;
      notesGeneration++; notesQuery=""; $("note-search").value=""; rememberJob(job.id);
      renderJob(job); schedulePoll(); refreshHistory(); window.scrollTo({top:0,behavior:"smooth"});
    } catch(error) { showError("form-error",error.message); refreshHistory(); }
    finally { submitting=false; renderSubmit(); }
  }
  function newTask(clear=true) {
    stopPolling(); currentJob=null; notesGeneration++; pendingLyricSave=null; notesResult=null;
    previewRevision=null; waveformData=null; waveformJobId=null; notesRevision=null;
    $("preview-player").pause(); $("preview-player").removeAttribute("src"); $("preview-player").load();
    $("result-card").hidden=true; $("home-view").hidden=false; $("new-task").hidden=true; $("lyric-review").open=false;
    document.querySelector('.page').classList.remove('has-task');
    storage.remove("midimidi-current-job"); const url=new URL(location.href); url.searchParams.delete("job"); history.replaceState(null,"",url);
    if(clear) { $("job-form").reset(); selectedAudioFile=null; selectedLyricsName=""; }
    showError("app-alert",""); showError("form-error",""); renderFileSelection(); renderSubmit(); workflow("prepare");
    refreshHistory(); window.scrollTo({top:0,behavior:"smooth"});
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
  $("manage-models").addEventListener("click",()=>{ setupPanelOpen=!setupPanelOpen; renderSetup(); if(!$("model-setup").hidden) $("model-setup").scrollIntoView({block:"start"}); });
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
  $("audio-drop").addEventListener("keydown",event=>{ if(event.key==="Enter"||event.key===" ") { event.preventDefault(); $("audio-file").click(); } });
  ["dragenter","dragover"].forEach(name=>$("audio-drop").addEventListener(name,event=>{ event.preventDefault(); $("audio-drop").classList.add("drag-over"); }));
  ["dragleave","drop"].forEach(name=>$("audio-drop").addEventListener(name,event=>{ event.preventDefault(); $("audio-drop").classList.remove("drag-over"); }));
  $("audio-drop").addEventListener("drop",event=>selectAudio(event.dataTransfer.files[0]));
  $("lyrics-file").addEventListener("change",async event=>{
    const file=event.target.files[0]; if(!file) return;
    if(!/\.(txt|lrc)$/i.test(file.name)) { showError("form-error",t("lyricTypeError")); return; }
    try { $("lyrics-text").value=decodeText(await file.arrayBuffer()); selectedLyricsName=file.name; renderFileSelection(); showError("form-error",""); }
    catch(error) { showError("form-error",error.message); }
  });
  $("lyrics-text").addEventListener("input",renderFileSelection);
  $("job-form").addEventListener("change",renderFileSelection);
  $("job-form").addEventListener("submit",submit);
  $("ui-language").addEventListener("change",event=>applyLanguage(event.target.value));
  $("new-task").addEventListener("click",()=>newTask());
  $("refresh-history").addEventListener("click",()=>{ refreshHistory(); checkHealth(); });
  $("more-history").addEventListener("click",()=>{ allHistory=!allHistory; renderHistory(); });
  $("cancel-job").addEventListener("click",()=>lifecycle("cancel"));
  $("retry-job").addEventListener("click",()=>lifecycle("retry"));
  $("beat-controls").addEventListener("click",event=>{ const button=event.target.closest("[data-beat-action]"); if(button) beatAction(button); });
  $("apply-preview").addEventListener("click",()=>updatePreview());
  $("preview-start").addEventListener("input",drawWaveform); $("preview-length").addEventListener("change",drawWaveform);
  $("waveform").addEventListener("click",event=>{
    if(!currentJob||active(currentJob)||requestBusy||!duration()) return;
    const rect=event.currentTarget.getBoundingClientRect(),value=(event.clientX-rect.left)/rect.width*duration();
    $("preview-start").value=Math.max(0,Math.min(duration()-.01,value)).toFixed(1); drawWaveform(); $("apply-preview").focus();
  });
  $("preview-player").addEventListener("timeupdate",()=>{ $("playback-position").textContent=time(($("preview-player").currentTime||0)+(currentJob?.summary?.preview_start_sec||0)); drawWaveform(); });
  $("preview-player").addEventListener("error",()=>{ if($("preview-player").getAttribute("src")) $("beat-feedback").textContent=t("waitingAudio"); });
  if(window.ResizeObserver) new ResizeObserver(drawWaveform).observe($("waveform"));
  $("review-lyrics").addEventListener("click",()=>{ $("lyric-review").open=true; $("lyric-review").scrollIntoView({behavior:"smooth",block:"start"}); });
  $("lyric-review").addEventListener("toggle",()=>{ if($("lyric-review").open) loadNotes(0); });
  $("note-search-form").addEventListener("submit",event=>{ event.preventDefault(); notesQuery=$("note-search").value.trim(); loadNotes(0); });
  $("notes-prev").addEventListener("click",()=>loadNotes(Math.max(0,notesOffset-20)));
  $("notes-next").addEventListener("click",()=>loadNotes(notesOffset+20));
  $("save-lyrics").addEventListener("click",async()=>{
    const changes=Object.entries(edits()).map(([id,lyric])=>({id:Number(id),lyric})); if(!changes.length||!currentJob) return;
    pendingLyricSave={id:currentJob.id,revision:currentJob.summary?.export_revision};
    if(!await mutate({action:"lyrics",changes})) pendingLyricSave=null;
  });
  $("download-all").addEventListener("click",()=>{ if(currentJob&&!active(currentJob)&&!requestBusy) location.assign(jobUrl()+"/download"); });
  window.addEventListener("beforeunload",stopPolling);
  setInterval(()=>{ renderElapsed(); if(!$("home-view").hidden&&!document.hidden&&Date.now()-historyFetched>10000) refreshHistory(); },1000);
  applyLanguage(uiLanguage); checkHealth(); refreshSetup(); refreshHistory();
  const restoredId=new URL(location.href).searchParams.get("job")||storage.get("midimidi-current-job");
  if(restoredId) openJob(restoredId);
})();
