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
- ユーザーは参考ベースのやり方を確認済み、実形状は調整指示。方式の再確認は不要。参考GLB SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281。独立不透明眼部・広い透過まつ毛面/まぶた面・顔支持面、基本形状と曲率を参考にし実データ流用しない。
- 参考node401非対称外周4次フーリエ/深度3次グラフから、対象固有眼部141v/252tri（112quad相当＋中心28tri）を設計。非多様体0、面間法線角最大4.87°。別経路で座標/接続SHA完全再現。design.json incremental_checkpoint.reference_style_reset.target_specific_carrierに式・係数・検証値保存。
- 5倍CPU原本皮膚診断：共通一律配置相当→調整後の過剰 正面43501→13106、側面19122→6889、不足4688/7880残。原本比IoU正面68.80→67.84%、側面21.41→33.37%。4方向可視1成分/穴0、外周遮蔽248/247/247/252（各252点）、局所皮膚交差306（p1=268,p2=38）、保護身体0。外観・接続未合格。比較画像2枚チャット提示、一時領域のみ。
- 再開：対象固有曲面を式で再現・SHA確認し、実断面から側面可視不足と局所支持面/正式rev18ループの関係を調整。自然な形状優先。独自楕円/細帯・旧毛束追加・全面改変を繰り返さない。透過まつ毛/まぶたは逐次検証。正式GUI・共面/接続・溶接/四角面化・UV/リグ動作・UE5・既存閉塞面4交差ペア未解決。モデル/正式BLEND/Dropbox無変更。履歴はGitのみ。
