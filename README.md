# 3DModel — 現在の引き継ぎ

## 現況（2026-12-09 JST）
- 工程00固定登録維持、工程01全再設計 STAGE01-EYES-001 revision35 / R-EYE-RESET-R00。保存GLB実体rev33。R00/工程01未合格、02以降禁止。旧revision34の皮膚追従・帯状まぶた/まつ毛は方式不一致で不採用（Git 3f4f0081a03cee2989d4d4436922a85e7dfbe34e）。位置・形状・密度を継承しない。
- 旧rev13/17/18・rev33を保全、旧開口/曲面を新設計基準にしない。原本顔・頬/鼻/こめかみ・身体primitive0・保護属性/67骨/逆バインド・元画像/アクション保護。原画寸法差許容、自然さ優先。参考データ直接流用禁止。

## 参考GLB（必須取得）
- AL_柳瀬 香_20261208_105410_705_50ca05dd3f85483697e569bf1ce9bbb0.glb、ライブラリID libfile_e2072965895c8191b0d965286e274e19、57767472 bytes / SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281。前回ID直接raw_file取得・SHA照合成功。今回同ID取得は File is not visible in the requested files surface. で失敗。ファイル名検索0件・現Project一覧に対象なし。ライブラリ消失の確認ではない。毎回 design.json incremental_checkpoint.full_redesign.reference_access で実体照合/取得。過去の寸法のみで参考確認済みとしない。

## 保存モデル・復元
- Dropbox /3DModel/character.glb 117608464 bytes / SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea。毎回実体照合、残存なしならdesign.json incremental_checkpoint.storage.automatic_handoff.checkpointで復元。今回残存rev33・原本SHA-256一致、再復元不要。固定GLB/正式BLEND/Dropbox変更なし。旧比較/一時比較保持。
- 原本 SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da。固定登録3120px/m、θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- 旧正式rev18 ac77a47 / BLEND SHA-256 806d47a674ea50099311287ecf33d81a2566d0c180cce26b48880f334ce8d051。

## 再開
- AGENTS.md最優先構造契約、task.md、design.json sheet_contract を必須適用。まぶた/まつ毛は独立した低密度板状湾曲面＋透過テクスチャ。物理外周と描画輪郭を分離。皮膚細分追従/細帯/個別毛束/面単位深度調整禁止。参考実体node440/442と無地・外周・内部辺を同一縮尺で比較し、構造不一致なら離隔最適化に進まない。
- 今回は修正規則を確認し参考GLB取得を試験、アクセスゲート未達。新規板状面未構築、正式GUI/実干渉/動作未検証。R00で実体確認後に独立面の構造審査、仮描画と全体配置を検証。R01/Muse未発行。
