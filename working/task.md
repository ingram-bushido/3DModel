# GPT直接作業（固定パス）
- task_id: STAGE01-EYES-001
- revision: 35（構造契約・参照取得の更新。保存GLB実体はrev33のまま）
- subtask: R-EYE-RESET-R00 / 原本からの全体配置設計
- 状態: GPT_R00_BLANK_PLATE_SUPPORT_NOT_PASSED
- 更新: 2026-12-10 JST

## 正本・保護
- AGENTS.mdの「眼部全再設計」を適用。現行設計はdesign.json incremental_checkpoint.full_redesign。旧試験はGit d8fc95bd14ec839e59986adb2e302172a681dddfに保全し、新設計へ継承しない。旧rev18は履歴上の部分合格、旧20点の物理開口を新設計の固定条件から外す。旧実体の変更/削除ではない。工程00登録・身体primitive0・頬/鼻/こめかみ/非対象顔・身体側接続・法線/UV/ウェイト/モーフ・67骨/逆バインド・元画像/アクション保護。
- 毎回最新保存GLB実体117608464 bytes / SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea を照合。残存なしならdesign.json incremental_checkpoint.storage.automatic_handoff.checkpointの復元手順を実行。前回のrev33・原本・原画SHA照合結果は履歴。今回は実体残存なし。指定非公開UTF-8コード・原本/正面原画SHAを照合し復元実行、rev33の容量/SHA完全一致。Dropbox固定GLB/正式BLEND変更なし。
- 原本original/model.glb SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da。参考GLB SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281。固定登録3120px/m、θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。

## 参考GLB実体の必須取得
- ライブラリID libfile_e2072965895c8191b0d965286e274e19、57767472 bytes、上記参考SHA-256。design.json incremental_checkpoint.full_redesign.reference_access のraw_file取得手順を使用。前回ID取得失敗は履歴。今回はユーザー添付 file_000000009f748206be4463f07aeb5939 の実体57767472 bytes/SHA一致、node401/440/442実メッシュ確認。別チャットのライブラリ経由アクセス未実証。実体なしに過去の寸法だけで参考依存設計を進めない。取得エラーを明記。

## 現行作業 R00（GPTのみ）
- AGENTS.md最優先の透過面構造契約と design.json incremental_checkpoint.full_redesign.sheet_contract を適用。旧revision34追従型まぶた229v/293tri、まつ毛1032v/1705triは方式不一致で不採用。位置・形状・網を継承しない。眼部/支持の未合格案も自動採用しない。旧記録 Git 3f4f0081a03cee2989d4d4436922a85e7dfbe34e。
- 参考実体node440/442の無地の外周・内部辺を正面/側面/斜めで確認。描画輪郭とは独立した少数制御辺・四角面主体の板状湾曲面を新規設計。皮膚三角面追従・細帯化・個別毛束・面単位の持上げ・過剰三角分割禁止。矩形/平面の強制なし。板の構造が違う場合は離隔最適化に進まず不合格とする。
- 構造審査後に全体配置と透過仮描画、実干渉・断面・全顔保護を検証。原本顔・固定登録・参考実データ流用禁止・一作業一部品・正式GUI・全品質条件維持。原画寸法差許容、自然さ優先。R01/Muse正式制作へ未合格で進まない。

## 現在位置
revision35 R00のみ、未合格。参考・原本・復元rev33のSHA一致。原本中央断面から板全体の滑らかな曲率を再設計、両板の一括前進0.65px(0.208mm)のみ、旧帯・皮膚細分追従・面単位持上げなし。眼73v/48quad+24tri、まつ毛48v/35quad、まぶた40v/28quad、皮膚208v/24quad+184tri。原本ring7境界160点・接触24点座標差0、原本外側p1/2 1310面・p0保持。診断の内側環状面と外側制約三角分割で正面投影自己重なり0。原本皮膚とのまつ毛/まぶた投影深度交差81/59→0/0、最低前後離隔0.052/0.375mm。新皮膚との眼/両板・板同士の正面投影深度交差0（正面正面積重複のみ、全3D証明でない）。可視眼幅正面19.55mm/右6.79mm、高さ11.28mm、原画概算20.83×11.54/6.70×12.34。新旧皮膚境界の160辺法線角中央値21.51°/最大73.86°で不合格。仮描画・正式GUI/全3D交差/UV/動作未検証。原本/rev33/正式BLEND不変。
比較 r00_comparison.png 443875 bytes / SHA-256 39bb9b55d10c5fb5390d0fb60e7fba16dd2398f6f794a6ef558867f4279910d3 はローカル/チャットのみ。Dropbox旧固定と既存一時比較保全、安全上書き不可、別名追加禁止。詳細design.json incremental_checkpoint.full_redesign.r00_layout_result。
R00のみ継続。外側原本皮膚を保持し新旧支持面の接線連続性を構造として改善、折返しを防ぎ、無地板・眼基面の自然な寸法/曲率を審査。構造審査前の仮描画、R01/Muse正式造形禁止。
