# 3DModel — 現在の引き継ぎ

## 現況（2026-12-08 JST）
- 工程00新登録維持。右目上縁rev13・下縁rev17・閉ループrev18部分合格。工程01未合格、工程02以降禁止。
- STAGE01-EYES-001 revision 33 / R-LASH-CURVE-GPT-001 / GPT_PROTOTYPE_INCOMPLETE。GPT直接試作、Muse指示なし。独立眼部曲面・白目虹彩一体テクスチャ方式。正式BLEND不変。

## 最新実体・引き継ぎ
- Dropbox /3DModel/character.glb（rev33、117608464 bytes）SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea。/3DModel/comparison.png（549512 bytes）SHA-256 9ebd3f1417591926f6cab1c1059e557590f152c6fa4371b316113707af396dbf。今回無変更、Dropbox直接再取得未実施。
- **再開必須ゲート**：毎回最新GLB実体・SHA確認。残存なしの場合はdesign.jsonのincremental_checkpoint.storage.automatic_handoff.checkpointの非公開UTF-8コード20,418 bytesを取得、原本・原画・コードSHA照合、実行し出力SHA一致確認。今回コードを実際に実行しrev33完全復元、原本/原画/復元GLB前後SHA一致。再添付不要。
- 原本 original/model.glb 117284996 bytes / SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da。原画・身体primitive0・非対象顔・67骨/逆バインド・元画像/アクション保護。
- 固定登録3120px/m、θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- rev18 ac77a47 / BLEND SHA-256 806d47a674ea50099311287ecf33d81a2566d0c180cce26b48880f334ce8d051。muse-work rev20 BLEND LFS 76b8d0fe104ea48772b63b78055a840ad378ba6e36d00c3125db4502b674d027、採用未判定。

## 最新の根元拘束設計（モデル無変更）
- 旧帯の共有109点/自由79点、7断面。旧帯が皮膚支持橋も担うため、根元・自由端を一律変位させない。原画二方向と実断面の事前検査で上側共有列39..69の連続31点を特定。全置換では既存毛束6/7の正面正解を失うことを確認。正解領域の維持を必須条件化。
- 毛束間の実共有8辺/根元9点に拘束した16v/14tri試験、根元誤差0、既存12primitiveとの非共面交差0（根元接触除外）、近共面面積重複0、非多様体0。正面不足4485→4383、側面10201→9983、過剰不変。新規黒帯原画外0、眼部遮蔽増加0（正面/側面/±45°）。静的接続成立の実証であり全体形状・追加毛束の採用ではない。
- 詳細・再現可能な根元ID/変位はtask.md、design.jsonのincremental_checkpoint.lash_full_contour_diagnosis.root_constrained_design_gate。比較画像チャット直接提示、一時領域のみ。

## 未完・再開
- 不採用になる自由形状の反復禁止。既存正解画素・実根元・断面を先に固定し、接続・交差・遮蔽・原画を同時に満たす単一連続輪郭だけ構成する。既存毛束6/7の正解領域/根元接触を明示し、上側31点の制御面の成立条件を確定。8辺の試験は接続条件として使用し孤立毛束として追加しない。既存閉塞面4交差ペア、溶接・四角面化、新規眼部リグ、正式2%、瞬目/視線、Blender/UE5未検証。正式制作Python自動造形禁止維持。採用GLB/正式BLEND/Dropbox固定画像無変更。
