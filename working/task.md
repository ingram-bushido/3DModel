# GPT直接作業（固定パス）
- task_id: STAGE01-EYES-001
- revision: 36（保存GLB rev33）
- subtask: R-EYE-RESET-R00-P3
- 状態: GPT_R00_P3_CE2_UTF8_REMOTE_BYTES_VERIFIED_LOCAL_REPLAY_EXACT_TRANSFER_PENDING
- 更新: 2026-12-11 JST

## 正本・保護
- AGENTS.md / design.json incremental_checkpoint.full_redesign を適用。P0/P1/P2 CPU方式検証済み、再審査不要。P3/R00/工程01未合格。原本/primitive0/頬/鼻/こめかみ/非対象/67骨/保護属性/固定登録/元画像/アクション/正式BLEND保護。第四部品、参考直接流用、R01/Muse/工程02以降禁止。
- rev33 117608464 bytes SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea は旧保存モデル、現行試作への代用禁止。原本 SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da、参考GLB 57767472 bytes SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281。毎回実体照合、rev33不在ならstorage.automatic_handoff.checkpointの正本復元、参考不在ならreference_access。原本/正式実体変更なし。

## 現行試作の復元・固定保存
- C＋E2はC153v/128quad＋既存顔連続面、E2独立まつ毛30v/20quad、D独立まぶた35v/24quad、楕円一体描画。前回実比較とのRGB一致99.974%正面/99.996%側面、側面まつ毛4748px。未合格の修正前基準であり正式採用ではない。過去の不完全復元やG、rev33単独の代替禁止。
- **旧ZIP直接取得を打ち切り、UTF-8実体復元チェックポイントを優先**。design.json incremental_checkpoint.full_redesign.r00_layout_result.last_visual_trial.utf8_checkpoint の実参照・取得・デコーダを使用。ce2_checkpoint_utf8.txt 634265 bytes SHA-256 1afbdfc74c44c1871c4104b4716de743819ac546507af529f23379aef7fae787。非公開ページに保存後、read_page_referenceの実テキスト本文を取得、本文と格納ZIP/旧比較PNG/ユーザー注記WebPの全復号バイトをSHA-256照合済み。実画像もfunctions.execで復号表示済み。メタデータ照合のみではない。公開GitHubに実体/画像/符号化データを置かない。
- 現環境では同SHAテキストから空の一時ディレクトリへ復号・ZIP内部3ファイル照合・楕円PNG再生成SHA一致。実行コードのROOTのみ一時パスに差し替えて再実行、NPZ/検証JSON/比較PNG SHAが前回と完全一致。NPZ 198133 bytes SHA-256 0316453441385e9ef94ea51eaeac6819ec73ec5fc79f1a70007d972d944b41ed、実行コード11200 bytes SHA-256 19e8a1f75e6d8aa6c61a9e58bf3d66ff914b8a6f3dc12c2a2a5fa00018f08187。比較PNG 282144 bytes SHA-256 d5d0944683cc449c8414d4ef534c339c32a442a2653849371ac2e104d7ab4da6。保存内容と再現性を確認。
- **残る制約**：files.materializeによる新テキストの直接コピーも不可視エラー。別チャットの実行環境への移送は未実証。非公開本文取得とPythonへの移送を区別する。既存ローカルテキストが同SHAなら即デコード、入力実体照合して作業継続。別環境でローカル不在なら認可された実体移送を検証。本文/全バイト/画像はfunctions.execで実取得可能、巨大な符号化データの会話展開・無制限転送試行・旧ZIP反復禁止。実行環境に届いていない段階で完全引き継ぎ済みと報告しない。ユーザー再添付要求不要。

## 現行の造形作業
- 参考GLBは手法のみ、原画に十分近づけ見た目を大きく変えない。100%一致不要。ユーザーの赤まつ毛/青眼部注記を実画像参照。側面の白目とまつ毛の相互位置・曲面形状を最優先で修正する。正しい姿勢・固定登録/α/顔遮蔽の原画/実試作比較と実輪郭・メッシュ枠を直接表示。既存候補C＋E2を修正前基準とする、参考外観の流用・生成線画・完全一致強制・局所反復禁止。今回の作業は保存経路修正のみ、造形未変更。正式面品質/閉眼/視線/反対眼/Blender/GPU/連続動作未合格・未検証。

## 保存
- 新UTF-8正本は非公開ページの固定リンクに置換、実本文・内容の再取得照合済み。旧ZIP/原画注記/旧比較は保全し、旧ZIPを主経路にしない。追加の正式GLBなし、Dropbox旧固定/一時比較不変。
