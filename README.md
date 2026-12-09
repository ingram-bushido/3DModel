# 3DModel — 現在の引き継ぎ

## 現況（2026-12-09 JST）
- 工程00固定登録維持。右目正式上縁rev13・下縁rev17・閉ループrev18部分合格。工程01未合格、02以降禁止。
- STAGE01-EYES-001 revision33 / R-EYE-REF-SHAPE-REVIEW-001 / SHAPE_REVIEW_PENDING_USER_VISUAL_CONFIRMATION。参考方式。原画間の目サイズ差は完全一致を強制せず違和感ない立体形状優先、残差明記。他の品質条件維持。参考の実形状を基準に形状案を先に確認。正式BLEND不変、Muse新指示なし。

## 最新実体・復元
- Dropbox /3DModel/character.glb 117608464 bytes / SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea。/3DModel/comparison.png 549512 bytes / SHA-256 9ebd3f1417591926f6cab1c1059e557590f152c6fa4371b316113707af396dbf。変更なし、直接再取得未実施。
- 毎回GLB実体/SHA確認。残存なしならdesign.json incremental_checkpoint.storage.automatic_handoff.checkpointの非公開UTF-8コード20,418 bytesを取得/原本・原画・コードSHA照合/実行/出力SHA照合。今回復元済みGLBを前後照合、原本/原画/参考/復元GLB前後SHA一致。
- 原本original/model.glb 117284996 bytes / SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da。身体primitive0・非対象顔・67骨/逆バインド・元画像/アクション保護。固定登録3120px/m、θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- rev18 ac77a47 / BLEND SHA-256 806d47a674ea50099311287ecf33d81a2566d0c180cce26b48880f334ce8d051。muse-work rev20 BLEND LFS 76b8d0fe104ea48772b63b78055a840ad378ba6e36d00c3125db4502b674d027、採用未判定。

## 最新設計確認
- 参考GLB AL_柳瀬 香_20261208_105410_705_50ca05dd3f85483697e569bf1ce9bbb0.glb SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281。右眼実形状node401/440/442を同座標・同縮尺で比較。独自楕円・細帯案は基準にしない。
- 参考外周/曲面を測定、別パラメータ網で確認用近似面181/577/337vを構成。正面/側面の参考シルエットIoU眼99.13/98.62%、上まつ毛97.63/98.36%、まぶた98.73/98.28%。全3部品同一スケールで原画上に配置。原画間寸法差は残す。高密度確認用面であり正式造形・直接流用・採用ではない。詳細task.md、design.json incremental_checkpoint.reference_style_reset.reference_shape_review。画像チャット提示、一時保存。
- 再開：形状認識のユーザー視覚確認を優先。確定後のみ参考構造に基づく対象固有の低密度面と支持面を逐次設計する。旧楕円/細帯反復禁止。参考実データ流用禁止。正式GUI、交差/遮蔽/接続、溶接/四角面化、UV/リグ動作、UE5、既存閉塞面4交差ペア未解決。採用モデル/正式BLEND/Dropbox無変更。履歴はGitのみ。
