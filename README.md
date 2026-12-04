# 3DModel — 現在の引き継ぎ

## 現況（2026-12-04 JST）
- **工程00合格・工程01未合格。右目上側開口縁rev8未合格、同一部分の修正のみ。工程02以降禁止。**
- STAGE01-EYES-001 revision 9 / R-UPPER-RIM-001 / READY（指示コミット6456dad）。GPT逐次審査方式を維持。左目・下縁・他部品へ進まない。
- AGENTS.md恒久仕様、working/task.md現行指示。MuseはGUI造形、GPTは設計・部分審査。Pythonは測定・保護・描画・保存補助のみ。

## 再開点
- rev8 muse-work 30fbb83bc5432ffad4b452d3bb40e32bf47d5c57 / 入力main 7950be4 / JSON blob 85ff0cf7452d0ac41c308eddccccfb9524bb8ac8。working/character_rebase.blend 11821419 bytes / SHA-256 7c6ed295ebc8b52779ffc64c752ed63dddd82c546d094d84f8cc72e5c3889e31。LFSポインタ照合済み、実体未取得。
- Rim_R_upperは独立11頂点/10辺/0面。GUI操作・再読込・非対象不変はMuse報告。rev7皮膚v2の不合格パッチは未採用のまま。再開BLENDから上縁のみ修正し全体をやり直さない。
- 原本 original/model.glb 117284996 bytes / SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da。原本・原画・非対象身体/顔・67骨/逆バインド・原本画像/アクション保護。局所編集範囲維持。
- 工程00基準 muse-work 05b5bb7 / JSON blob b2b38ccebb8b0e3a9a8f751b4a725eb12ce2b434。3120px/m正投影、角度/du/dv 正面0/1252.7096/3285.2456、左90/1183.4812/3266.0404、右-90/1308.5188/3260.7904、背180/1241.67008/3251.00496。実寸・登録固定。

## rev8審査・今回の修正
- GPTは返却11頂点の座標を添付原画に独立投影。正面は黒いまつ毛の外側上端をなぞり、対応側面（ph3_00084_1.png）では大半が目より上。旧opening_top/flood上端が誤った目標。正面平均0.47/0.63%は採用不可。側面トレース/数値誤差なし。
- 原画正面・対応側面でまつ毛外側上端と実可視開口上縁（白目/虹彩と主帯下端の境界）を別色で手動トレース。目頭/目尻・可視区間を明示し、旧パッチの深度に拘束せずRim_R_upperのみGUI修正。不可視部を測定済みとしない。固定登録で双方向2%目標・曲率/連続性を確認。
- 原画トレース座標・実GUI前後・原画重ね合わせ・斜めワイヤー・全顔保護確認を直接提示。保存後再読込、局所/保護検証。固定BLEND/JSON/比較PNGをmuse-workへ返却し停止。GLB再出力・全身再監査不要。必要な検証コードのみ固定パス更新。

## 返却・未検証
- rev8比較PNG blob ef6ef67a5a491090f084e74c0811cb3cdea65d5c / Muse報告SHA c1f13111b43c9751598edb287696787cbba1bcf26a89f547663a2ec430dee404。GPTは取得できたが画像表示未確認、独立投影は返却JSON座標による。BLEND実体/GUI操作/非対象差分の独立検証は未完。
- diagnostic_rebase.glbはrev5旧版（SHA b75f017fcabe49f470fec356ac612c46f67185ea81e35eae6f4045837e58ab0d）。rev7皮膚、Blink/gaze、UE5未検証。過去記録はGit履歴のみ。main変更は指示・READMEのみ。
