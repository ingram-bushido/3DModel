# 3DModel — 現在の引き継ぎ

## 現況（2026-12-10 JST）
- 工程00固定登録維持、工程01全再設計 STAGE01-EYES-001 revision35 / R-EYE-RESET-R00。保存GLB実体rev33。R00/工程01未合格、02以降禁止。旧revision34の皮膚追従・帯状まぶた/まつ毛は方式不一致で不採用（Git 3f4f0081a03cee2989d4d4436922a85e7dfbe34e）。位置・形状・密度を継承しない。
- 旧rev13/17/18・rev33を保全、旧開口/曲面を新設計基準にしない。原本顔・頬/鼻/こめかみ・身体primitive0・保護属性/67骨/逆バインド・元画像/アクション保護。原画寸法差許容、自然さ優先。参考データ直接流用禁止。

## 参考GLB（必須取得）
- AL_柳瀬 香_20261208_105410_705_50ca05dd3f85483697e569bf1ce9bbb0.glb、ライブラリID libfile_e2072965895c8191b0d965286e274e19、57767472 bytes / SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281。今回も既存添付 file_000000009f748206be4463f07aeb5939 実体容量/SHA一致、node401/440/442実データ確認。前回ライブラリID取得失敗は履歴、別チャットのライブラリアクセス未実証。毎回 design.json incremental_checkpoint.full_redesign.reference_access で実体照合/取得。過去の寸法のみで参考確認済みとしない。

## 保存モデル・復元
- Dropbox /3DModel/character.glb 117608464 bytes / SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea。毎回実体照合、残存なしならdesign.json incremental_checkpoint.storage.automatic_handoff.checkpointで復元。今回はrev33残存なし→指定非公開UTF-8コード取得・コード/原本/正面原画SHA照合・実行・rev33容量/SHA完全一致。固定GLB/正式BLEND/Dropbox変更なし。旧比較/一時比較保持。
- 原本 SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da。固定登録3120px/m、θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- 旧正式rev18 ac77a47 / BLEND SHA-256 806d47a674ea50099311287ecf33d81a2566d0c180cce26b48880f334ce8d051。

## R00結果・再開
- 板全体の滑らかな曲率/傾きと独立眼・環状皮膚支持を試験。眼73v/48quad+24tri、まつ毛48v/35quad、まぶた40v/28quad、皮膚208v/24quad+184tri。原本ring7 160点、接触24点座標差0、外側p1/2 1310面保持。正面投影自己重なり0。両板を一括0.65px(0.208mm)前進、局所持上げなし。原本皮膚との投影深度交差まつ毛81→0、まぶた59→0、最低前後離隔0.052/0.375mm。新皮膚・眼・両板の正面正面積交差0、全3D証明ではない。
- 可視眼幅正面19.55/右6.79mm、高さ11.28mm。原画概算20.83×11.54/6.70×12.34mm。新旧皮膚境界の160辺法線角中央値21.51°/最大73.86°、接線未合格。仮描画・正式GUI/UV/動作/全3D交差未検証。原本/rev33/正式BLEND変更なし。詳細design.json incremental_checkpoint.full_redesign.r00_layout_result。R00未合格。
- 統合比較 r00_comparison.png 443875 bytes / SHA-256 39bb9b55d10c5fb5390d0fb60e7fba16dd2398f6f794a6ef558867f4279910d3、顔のみ無地・枠・断面、チャット/ローカル保存。Dropbox旧固定/一時比較保持、安全上書き不可、別名追加禁止。
- R00継続、接線連続性の構造改善と独立板の無地審査。皮膚細分追従/帯/面単位持上げ、構造審査前の仮描画、R01/Muse正式造形禁止。
