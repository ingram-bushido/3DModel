# 3DModel — 現在の引き継ぎ

## 現況（2026-12-05 JST）
- **工程00の採用基準維持。工程01未合格。右目上側開口縁rev9未合格・正面採用保留。工程02以降禁止。**
- STAGE01-EYES-001 revision 10 / R-UPPER-RIM-001 投影整合性の限定診断 / READY（指示コミット2fa07c7）。同じ上縁の位置調整を繰り返さず、登録差・原画可視区間・原本表面の奥行き選択を切り分ける。診断のみ、造形禁止。GPT逐次審査、Muse GUI主工程を維持。
- AGENTS.md恒久仕様、working/task.md現行指示。GPTは設計・独立審査、MuseはGUI実装・実ファイル検証。Python自動造形禁止。

## 再開点
- rev9 muse-work 36736a33e5b1df29ae8bccf3ba58117fdd527d5d / 入力main f6e845e / JSON blob de4220bf70f450adbde9803637535d96c39e3aba。working/character_rebase.blend 11819183 bytes / SHA-256 c714512d1b9050d7053a42f171c3d5b856ffba11563a710115bcb87e29c58edc。LFSポインタ一致、BLEND実体独立未取得。比較PNG報告SHA 321fc116451e722cbeedf1f963321cd18a55c658107e890653b683e07b917dcb、チャット添付画像は視覚確認済み、リモートPNG実体独立未照合。
- Rim_R_upper 11頂点/10辺/0面。GUI編集・保存後再読込・非対象28オブジェクト不変はMuse報告。rev7皮膚v2パッチ未採用、白い破片が残る。今回BLEND編集禁止。原本/原画/非対象身体・顔/67骨・逆バインド/原本画像・アクション保護。
- 原本 original/model.glb 117284996 bytes / SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da（GPT添付原本実体SHA一致）。工程00基準 muse-work 05b5bb7 / JSON blob b2b38ccebb8b0e3a9a8f751b4a725eb12ce2b434。3120px/m正投影、θ/du/dv 正面0/1252.7096/3285.2456、左90/1183.4812/3266.0404、右-90/1308.5188/3260.7904、背180/1241.67008/3251.00496。登録変更禁止。

## rev9審査と今回の診断
- 正面の開口上縁定義改善。双方向平均0.232/0.665mm（0.70/2.00%）、最大0.852/3.696mm。側面5.733/7.115mm（17.20/21.34%）、平均高さ差+7.44mmで未合格。GPTは返却座標を実原画に独立投影し、側面で目より上に浮くことを確認。目尻端・曲率・奥行き未確定。
- rev9引用虹彩中心の生画像y差1.82px、固定dv差24.4552px（7.838mm）、登録後高さ差7.255mm。原画単独の投影矛盾と断定不可。GPT診断限定の側面+22.6352px移動でも形状/奥行き不一致が残る。固定登録は維持。可視虹彩重心は同一3D点とは限らない。
- revision10で同一解剖点の非眼部ランドマーク、側面可視境界/遮蔽、原本レイキャストの支持面を限定診断。正面/側面2%の両立可能性を検証し、GPT設計裁定まで造形停止。固定BLEND不変、working/muse_result.json・working/comparison.png・必要時検証コードのみ返却、実画像添付・リモート照合必須。

## 未検証
- rev9 BLEND実体、保護差分、リモートPNG実体のGPT独立照合未完。diagnostic_rebase.glbはrev5旧版（SHA b75f017fcabe49f470fec356ac612c46f67185ea81e35eae6f4045837e58ab0d）。皮膚、Blink/gaze、UE5未合格/未検証。履歴はGitのみ、main変更は指示・READMEのみ。
