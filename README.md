# 3DModel — 現在の引き継ぎ

## 現況（2026-12-08 JST）
- 工程00新登録維持。右目上縁rev13・下縁rev17・閉ループrev18部分合格。工程01未合格、工程02以降禁止。
- STAGE01-EYES-001 revision 33 / R-LASH-CURVE-GPT-001 / GPT_PROTOTYPE_INCOMPLETE。GPT直接試作、Muse指示なし。独立眼部曲面・白目虹彩一体テクスチャ方式。正式BLEND不変。

## 最新実体・引き継ぎ
- Dropbox /3DModel/character.glb（rev33、117608464 bytes）SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea。/3DModel/comparison.png（549512 bytes）SHA-256 9ebd3f1417591926f6cab1c1059e557590f152c6fa4371b316113707af396dbf。固定2ファイル存在/容量確認。今回変更なし、Dropbox直接再取得未実施。
- **新規チャットでの完全復元を実証済み**。design.jsonのincremental_checkpoint.storage.automatic_handoff.checkpointにある非公開UTF-8コード20,418 bytesを取得。原本・原画・コードSHAを確認し、指定コマンドで復元したGLBのSHA・容量がrev33と一致。ユーザー再添付不要。Dropbox直接取得の再試行不要。
- 原本 original/model.glb 117284996 bytes / SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da。原画・身体primitive0・非対象顔・67骨/逆バインド・元画像/アクション保護。
- 固定登録3120px/m、θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- rev18 ac77a47 / BLEND SHA-256 806d47a674ea50099311287ecf33d81a2566d0c180cce26b48880f334ce8d051。muse-work rev20 BLEND LFS 76b8d0fe104ea48772b63b78055a840ad378ba6e36d00c3125db4502b674d027、採用未判定。

## 最新診断（モデル無変更）
- rev33上側曲面帯35v/44tri・根元13点固定、旧2束目8tri保持。新規面の保存非共面交差0、モーフ四組合せ縮退0、既存閉塞面4交差ペア残存。
- 5倍CPU unlit診断の新ROI：正面IoU68.19%、不足4485/過剰5391、側面28.45%、不足10201/過剰7490。側面過剰の50.49%（3782画素）は保護身体primitive0、旧帯primitive5は2196画素。追加毛束のみでは解決不能。
- 旧帯共有境界109点の黒帯外2px超は正面38/側面44。黒画素を失わない133面の除去診断で過剰は正面3860/側面7365、不足不変。側面改善限定、不採用。
- 二方向同時可視の候補領域検査（既存帯範囲+3mm、深度余裕0.1mm）では側面不足10201中5490のみ候補あり、4711は限定条件で不可。実形状成立の証明ではない。詳細task.md/design.jsonのincremental_checkpoint.lash_full_contour_diagnosis。

- 前回候補不可4711画素を保存PNGから完全抽出し、原本保護身体18665triで再分類。+3mm：範囲外1240、正面同高黒帯なし885、保護身体遮蔽635（primitive0面5089/5090）、身体単独通過1951。+5mm：0/935/635/3141、+8/+12mm改善なし。正面黒帯外で身体に隠れる候補0。詳細design.jsonのprotected_occlusion_analysis。今回rev33実体は現環境に残存せず、再復元未実施。全表示面との照合未完。原本/原画SHA一致、形状変更なし。

## 未完・再開
- rev33完全復元・SHA照合後、+5mm範囲で全表示面の深度・面IDを確認し、身体単独通過3141画素を妨げる残存面を特定。皮膚支持面と独立まつ毛の一続きの可視輪郭を再設計・検証する。身体/原本の無断改変・突起追加反復禁止。今回モデル・正式BLEND・Dropbox固定比較画像は未変更。既存閉塞面交差4ペア、溶接・四角面化、新規眼部リグ、正式2%、瞬目/視線、Blender/UE5未検証。正式制作のPython自動造形禁止維持。履歴はGitのみ。
