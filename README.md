# 3DModel — 現在の引き継ぎ

## 現況（2026-12-09 JST）
- 工程00固定登録維持。右目正式上縁rev13・下縁rev17・閉ループrev18部分合格。工程01未合格、02以降禁止。
- STAGE01-EYES-001 revision33 / R-EYE-REF-TARGET-CARRIER-001 / GPT_PROTOTYPE_INCOMPLETE。参考方式。原画間の目サイズ差は完全一致を強制せず違和感ない立体形状優先、残差明記。他の品質条件維持。参考方式はユーザー確認済み、対象固有形状は調整中。正式BLEND不変、Muse新指示なし。

## 最新実体・復元
- Dropbox /3DModel/character.glb 117608464 bytes / SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea。/3DModel/comparison.png 549512 bytes / SHA-256 9ebd3f1417591926f6cab1c1059e557590f152c6fa4371b316113707af396dbf。変更なし、直接再取得未実施。
- 毎回GLB実体/SHA確認。残存なしならdesign.json incremental_checkpoint.storage.automatic_handoff.checkpointの非公開UTF-8コード20,418 bytesを取得/原本・原画・コードSHA照合/実行/出力SHA照合。今回復元済みGLBを前後照合、原本/原画/参考/復元GLB前後SHA一致。
- 原本original/model.glb 117284996 bytes / SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da。身体primitive0・非対象顔・67骨/逆バインド・元画像/アクション保護。固定登録3120px/m、θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- rev18 ac77a47 / BLEND SHA-256 806d47a674ea50099311287ecf33d81a2566d0c180cce26b48880f334ce8d051。muse-work rev20 BLEND LFS 76b8d0fe104ea48772b63b78055a840ad378ba6e36d00c3125db4502b674d027、採用未判定。

## 最新設計
- ユーザー確認済み参考方式：独立不透明眼部、広い透過まつ毛/まぶた、顔支持構造。対象固有眼部141v/252triはdesign.json incremental_checkpoint.reference_style_reset.target_specific_carrierから復元。原画間寸法差許容。原本頬/非対象顔保護、参考実データ流用禁止。
- 原本内周160点から一周連続した内部折返し面640v/960tri（480quad相当）を隔離試作。根元変位0、160共有辺の接続方向一致、非多様体0、既存皮膚/自己非共面交差0。3断面の接触1/1/2→2/2/2、新規面後端は4方向で1440/1440点遮蔽。眼部との交差97ペア、接線角最大40.03°、眼外周遮蔽は改善なし、正面の原画正解135画素減。正式rev18 20点とは異なる原本内周での試験。全頭部4方向2倍CPU比較で皮膚変位0mm/変更面0、眼部外接範囲+1mm外・頬行480以降差分0。
- 詳細・再現式はtask.md/design.jsonのreference_style_reset.internal_return_trial。比較2枚チャット提示、一時保存。静的内部支持の成立性確認、正式採用なし、正式GLB/BLEND/Dropbox無変更。
- 再開：内部折返しの方式を維持し、正式20点との3D関係を確定、低密度面と接線/眼部外周隠れを検証。頬外面・正式開口固定。個別調整/全面改変反復禁止、各単位全頭部比較。正式GUI・共面/接続・溶接/四角面化・UV/リグ動作・UE5・既存閉塞面4交差ペア未解決。履歴はGitのみ。
