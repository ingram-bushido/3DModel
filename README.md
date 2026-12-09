# 3DModel — 現在の引き継ぎ

## 現況（2026-12-09 JST）
- 工程00固定登録維持。右目正式上縁rev13・下縁rev17・閉ループrev18部分合格。工程01未合格、02以降禁止。
- STAGE01-EYES-001 revision 33 / R-EYE-REF-SUPPORT-GPT-001 / GPT_PROTOTYPE_INCOMPLETE。ユーザー指示の参考GLB方式に設計を変更。現行rev33は診断用、旧黒帯形状固定・毛束追加を中止。正式BLEND不変。Muse新指示なし。

## 最新実体・復元
- Dropbox /3DModel/character.glb 117608464 bytes / SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea。/3DModel/comparison.png 549512 bytes / SHA-256 9ebd3f1417591926f6cab1c1059e557590f152c6fa4371b316113707af396dbf。無変更、直接再取得未実施。
- 毎回GLB実体/SHA確認。残存なしの場合はdesign.json incremental_checkpoint.storage.automatic_handoff.checkpointの非公開UTF-8コード20,418 bytesを取得/原本・原画・コードSHA照合/実行/出力SHA照合。今回実行してrev33完全一致、原本/原画/参考/復元GLB前後SHA一致。
- 原本original/model.glb 117284996 bytes / SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da。身体primitive0・非対象顔・67骨/逆バインド・元画像/アクション保護。固定登録3120px/m、θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- rev18 ac77a47 / BLEND SHA-256 806d47a674ea50099311287ecf33d81a2566d0c180cce26b48880f334ce8d051。muse-work rev20 BLEND LFS 76b8d0fe104ea48772b63b78055a840ad378ba6e36d00c3125db4502b674d027、採用未判定。

## 最新設計
- 添付参考GLB AL_柳瀬 香_20261208_105410_705_50ca05dd3f85483697e569bf1ce9bbb0.glb、SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281。各眼145v/252tri/開放辺36・専用眼球骨、白目虹彩一体不透明曲面、独立まつ毛676v/1224tri/53モーフ、1024² MASK（テクスチャ91.62%除外、単独投影正面9.9%/側面8.2%可視）、独立まぶた334v/518tri/53モーフ、顔5062v/8736tri/53モーフ。構造のみ参考、実データ流用禁止。
- 原画白目虹彩手動トレースと5倍CPU診断：現行不足98/3704、同時可視候補41802/42221・13857/15278。独立不透明曲面の隔離試験298v/530tri、全298制御点余裕成立、側面不足3704→1737、正面98→282、旧帯69/5面814/815と試験面10交差2。形状採用なし。詳細task.md、design.json incremental_checkpoint.reference_style_reset。比較画像チャット提示、一時保存。
- 再開：旧帯の皮膚支持面と描画部を区別し、右目開口と支持面を原画/実断面で設計し直す。既存黒帯や前面可視輪郭を眼部曲面の固定外形としない。まず支持面の成立、次に白目虹彩一体独立曲面、次に透過まつ毛を逐次検証。正式rev18開口/保護身体を維持。GUI正式造形・動作・正式2%・四角面/溶接・リグ・UE5・既存閉塞面交差4ペア未解決。モデル・正式BLEND・Dropbox無変更。履歴はGitのみ。
