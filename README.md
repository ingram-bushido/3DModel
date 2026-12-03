# 3DModel — 現在の引き継ぎ

## 現況（2026-12-03 JST）
- **工程00未合格。モデル編集・工程01開始禁止。** GPTは設計・指示・独立合否判定、MuseはBlender実装・描画・検証・返却。恒久仕様はAGENTS.md、現行指示はworking/task.md。
- 現行タスク: STAGE00-REGISTER-002 revision 2 / READY（指示コミット9670c6f）。rev1（muse-work 4388aac15da943849a759ff286c26cd98af688ee）は審査済み・不合格。制作基準の再選定・全候補再監査は不要。
- 制作基準: original/model.glb（117284996 bytes / SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da）。旧working/character.blend、working/diagnostic.glb、reference/diagnostic_202612021717.glbおよび別添eyes_splitは不採用比較資料。原本・原画・旧モデルは変更しない。旧BLENDの正しいSHA-256は0cebfeb8010634b8d530befe6304f45650a50b7b7d35e305d9bb8b0e54f65020（LFSポインタ・Muse実測報告）。

## 確定事項・確認範囲
- GPTは添付原本と原画4枚のSHA-256を独立照合済み。原本GLBは9メッシュ・67ジョイント・39画像・6 weightsアニメーション。IcosphereはGLBに存在せずBlender内の発生条件は未確認。リグの存在は全行列・ウェイト・動作の健全性を保証しない。
- 原画: ph3_00078_.png=正面、ph3_00084_.png=画面左向き側面、ph3_00084_1.png=画面右向き側面、ph3_00087_.png=背面。各SHAは現行task.md参照。改名・反転・変形禁止。
- 共通3120 px/m、正投影、方向別平行移動、目元非依存登録を採用。原画非白領域高さ3124/3127/3127/3119px（RGB和<715、近似）。原本皮膚を採用し、眼球殻・まつ毛・まぶたは暫定。頬パッチのUV/材質原因説は未確定。旧加工形状を無条件に継承しない。V65材質パッチ全域の編集は禁止。

## 未合格項目と再開点
- 右側面y595の顎外縁x1400と報告x1355に45px差。正面y575は首幅代理点で顎先はy606〜610。y608で原画目高さ比約0.369、モデル側は同一定義未計測。0.316対0.319で形状差なしとは確定できない。
- 右側面登録計算欠落、sheet欠落キー参照、phase分岐不完全、全身比較・可視開口/目頭/目尻/上縁評価不足、虹彩の比較定義不一致。実カメラ・描画状態を明示し同一計算からJSON/PNG生成。左右側面・斜めの部品証拠を補う。
- Museはmainのworking/task.md revision 2を実行。有効なrev1証拠を条件照合して再利用し残件だけ修正。返却先はmuse-workのworking/muse_result.json、working/comparison.png、scripts/muse_baseline_audit.py。保存後再取得・SHA照合。GPTが独立審査するまで工程00は未合格。

## 直近の返却識別・制約
- rev1 JSON blob 4c46abf403d184debafb1224a3c639a0a93ca5da、コード blob 628678e36c0d2f2d9eb89cc3d1139f38da4d9b42 はGPT取得済み。比較PNG blob 06cc2fba6eadcb7bd215fafaa4eeff4517364756（3959089 bytes、メタデータ確認）。報告SHA-256 746c4be4f1f3557057f4ddb78ddc0a9f7be7a69e2db3862dbeb81498f472c249 は実体未照合（RPCエラー）。比較PNG独立視覚検証・GPT側Blender再実行・動的検証・UE5・CLI/LFS pushは未確認。モデル変更なし。
- 過去の詳細ログはGit履歴（整理前: 1c90ed8b721da2acf7be6b690a2a72edb917bd1b のREADME.md）に保持。現在のREADMEには過去ログを追記しない。今回の整理は文書のみで、現行タスク・モデル・成果物・合否は変更しない。
