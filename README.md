# 3DModel — 現在の引き継ぎ

## 現況（2026-12-09 JST）
- 工程00固定登録維持。右目正式上縁rev13・下縁rev17・閉ループrev18部分合格。工程01未合格、02以降禁止。
- STAGE01-EYES-001 revision33 / R-EYE-REF-CARRIER-GPT-001 / GPT_PROTOTYPE_INCOMPLETE。参考方式。原画間の目サイズ差は完全一致を強制せず違和感ない立体形状優先、残差明記。他の品質条件維持。眼部基準面を先に設計し支持面を逐次検証。AGENTS.md更新。正式BLEND不変、Muse新指示なし。

## 最新実体・復元
- Dropbox /3DModel/character.glb 117608464 bytes / SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea。/3DModel/comparison.png 549512 bytes / SHA-256 9ebd3f1417591926f6cab1c1059e557590f152c6fa4371b316113707af396dbf。変更なし、直接再取得未実施。
- 毎回GLB実体/SHA確認。残存なしならdesign.json incremental_checkpoint.storage.automatic_handoff.checkpointの非公開UTF-8コード20,418 bytesを取得/原本・原画・コードSHA照合/実行/出力SHA照合。今回復元済みGLBを前後照合、原本/原画/参考/復元GLB前後SHA一致。
- 原本original/model.glb 117284996 bytes / SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da。身体primitive0・非対象顔・67骨/逆バインド・元画像/アクション保護。固定登録3120px/m、θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- rev18 ac77a47 / BLEND SHA-256 806d47a674ea50099311287ecf33d81a2566d0c180cce26b48880f334ce8d051。muse-work rev20 BLEND LFS 76b8d0fe104ea48772b63b78055a840ad378ba6e36d00c3125db4502b674d027、採用未判定。

## 最新設計
- 参考GLB AL_柳瀬 香_20261208_105410_705_50ca05dd3f85483697e569bf1ce9bbb0.glb SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281。参考の一体不透明眼部、独立透過まつ毛/まぶた、顔支持構造を採用目標。実データ流用禁止。
- 原本眼部基面を参考に非球面の3次深度グラフ基準面145v/264tri（120quad相当+中心24tri）を設計、非多様体0、意図した開放24辺、面間法線角最大13.36°。式・係数から独立完全再現し座標・indices SHA一致。詳細design.json incremental_checkpoint.reference_style_reset.natural_carrier_design。正式GLBは増やさない。
- 原本皮膚を用いた5倍CPU診断、正面不足6420→4163/過剰9815→12506、側面不足10607→7348/過剰6544→6314。4方向可視領域各1成分。周縁0.1mm遮蔽216サンプル×4方向中側面11が未達。保護身体交差0、眼周囲皮膚との非共面内部交差306ペア。局所周縁補正では解決せず。単体基準面の設計確認、統合未合格。比較2枚チャット提示、一時保存。
- 再開：保存式から基準面復元・SHA照合。実断面で局所支持面との不整合を解消し、正式rev18ループ・保護皮膚維持。完全一致の無理な変形、同じ周縁補正、旧毛束追加、全面改変禁止。支持面成立後に独立眼部一体テクスチャ/透過まぶた/まつ毛を逐次検証。正式GUI・共面接触/溶接・リグ動作・正式2%比較・UE5・既存閉塞面4交差ペア未解決。モデル/正式BLEND/Dropbox無変更。履歴はGitのみ。
