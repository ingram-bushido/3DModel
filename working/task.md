# GPT直接作業（固定パス）
- task_id: STAGE01-EYES-001
- revision: 35（構造契約・参照取得の更新。保存GLB実体はrev33のまま）
- subtask: R-EYE-RESET-R00 / 原本からの全体配置設計
- 状態: GPT_R00_BLANK_PLATES_NOT_PASSED
- 更新: 2026-12-09 JST

## 正本・保護
- AGENTS.mdの「眼部全再設計」を適用。現行設計はdesign.json incremental_checkpoint.full_redesign。旧試験はGit d8fc95bd14ec839e59986adb2e302172a681dddfに保全し、新設計へ継承しない。旧rev18は履歴上の部分合格、旧20点の物理開口を新設計の固定条件から外す。旧実体の変更/削除ではない。工程00登録・身体primitive0・頬/鼻/こめかみ/非対象顔・身体側接続・法線/UV/ウェイト/モーフ・67骨/逆バインド・元画像/アクション保護。
- 毎回最新保存GLB実体117608464 bytes / SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea を照合。残存なしならdesign.json incremental_checkpoint.storage.automatic_handoff.checkpointの復元手順を実行。前回のrev33・原本・原画SHA照合結果は履歴。今回の取得試験では残存rev33と原本のSHA-256一致を確認。再復元不要。Dropbox固定GLB/正式BLEND変更なし。
- 原本original/model.glb SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da。参考GLB SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281。固定登録3120px/m、θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。

## 参考GLB実体の必須取得
- ライブラリID libfile_e2072965895c8191b0d965286e274e19、57767472 bytes、上記参考SHA-256。design.json incremental_checkpoint.full_redesign.reference_access のraw_file取得手順を使用。前回ID取得失敗は履歴。今回はユーザー添付 file_000000009f748206be4463f07aeb5939 の実体57767472 bytes/SHA一致、node401/440/442実メッシュ確認。別チャットのライブラリ経由アクセス未実証。実体なしに過去の寸法だけで参考依存設計を進めない。取得エラーを明記。

## 現行作業 R00（GPTのみ）
- AGENTS.md最優先の透過面構造契約と design.json incremental_checkpoint.full_redesign.sheet_contract を適用。旧revision34追従型まぶた229v/293tri、まつ毛1032v/1705triは方式不一致で不採用。位置・形状・網を継承しない。眼部/支持の未合格案も自動採用しない。旧記録 Git 3f4f0081a03cee2989d4d4436922a85e7dfbe34e。
- 参考実体node440/442の無地の外周・内部辺を正面/側面/斜めで確認。描画輪郭とは独立した少数制御辺・四角面主体の板状湾曲面を新規設計。皮膚三角面追従・細帯化・個別毛束・面単位の持上げ・過剰三角分割禁止。矩形/平面の強制なし。板の構造が違う場合は離隔最適化に進まず不合格とする。
- 構造審査後に全体配置と透過仮描画、実干渉・断面・全顔保護を検証。原本顔・固定登録・参考実データ流用禁止・一作業一部品・正式GUI・全品質条件維持。原画寸法差許容、自然さ優先。R01/Muse正式制作へ未合格で進まない。

## 現在位置
revision35 無地板状面試験を実施、未合格。参考実体は添付からSHA/容量一致、原本/rev33も一致。参考右側眼401=145v/252tri、まつ毛440=338v/612tri、まぶた442=167v/259tri。新規眼49v/32quad+16tri、まつ毛48v/35quad、まぶた40v/28quad。全て独立、旧帯/皮膚追従なし。共通縮尺の無地・ワイヤー、原本上の枠と断面を作成。板状外周/切欠きは成立方向だが側面湾曲・眼の傾きが参考と異なる。原本皮膚との正面投影重複の深度符号逆転（交差）眼64、まつ毛81、まぶた59組。全3D交差件数ではない。新支持面/仮描画/正式GUI/動作未実施。原本・rev33・正式BLEND不変。
比較 r00_comparison.png 519685 bytes SHA-256 28c65fef2003c2e5423c3dd7aa8cb5bc68ff77f1b20081120b0f7595993f8882 はチャット/ローカルのみ、旧Dropbox固定/一時比較保持。安全上書き不可、別名追加禁止。詳細 design.json incremental_checkpoint.full_redesign.r00_layout_result。
R00のみ継続。板全体の湾曲・傾き・原本局所支持を新規設計し、無地と実外周/内部辺で構造審査。過剰細分化、皮膚追従、帯形状、面単位持上げ禁止。未合格のまま仮描画・R01/Museへ進まない。
