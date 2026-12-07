# 3DModel — 現在の引き継ぎ

## 現況（2026-12-07 JST）
- 工程00新登録維持。右目上縁rev13・下縁rev17・閉ループrev18部分合格。工程01未合格、工程02以降禁止。
- STAGE01-EYES-001 revision 24 / R-EYE-CLOSURE-GPT-002 / GPT_PROTOTYPE_INCOMPLETE。GPT直接試作、Muse指示なし。参考GLBの白目虹彩一体テクスチャ独立曲面方式。rev20椀状眼窩は前提にしない。正式BLEND不変。

## 原本・正式チェックポイント
- original/model.glb 117284996 bytes / SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da（再照合一致）。原画・身体primitive0・非対象顔・67骨/逆バインド・画像/アクション保護。
- 採用登録3120px/m、θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- rev18 ac77a47 / BLEND SHA-256 806d47a674ea50099311287ecf33d81a2566d0c180cce26b48880f334ce8d051。muse-work rev20 JSON blob cbbbbc662a7c95512801cd86c25d9d587636389e、BLEND LFS 76b8d0fe104ea48772b63b78055a840ad378ba6e36d00c3125db4502b674d027、採用未判定。
- 参考GLB SHA-256 e2961a0a49a45c9e6ad098ba25dfbfd16d89b529bbc868b798136c4b70f7943b。参考データ流用なし。

## GPT試作・最新検証
- rev21右目132v/110設計quad（GLB220tri）、原画一体テクスチャ、旧右目ノード70分離。rev22/23は保存座標から復元し両SHA一致。rev23閉塞面255v/602e/348tri、右V65皮膚境界160点一致、旧仮遮蔽板を外した。
- rev24は閉塞面内部95点のみ奥行きを修正。r=0.5〜3mmの6候補からr=3mmを選択（詳細式task.md/design.json）。境界法線角度差中央値74.85→15.26°、90パーセンタイル109.98→95.27°。局所残差未解決。身体5primitive・新右目との非共面交差0（微小縮小検査、共面未検証）。正面/右45°/側面の右目可視42183/33760/12695、マスク差0、反対眼露出0。比較は無照明静的投影で、色境界残存。
- GLB再読込255v/348tri、境界160点float32完全保持。変更は閉塞面POSITION/NORMALのみ、他のBIN・定義、接続/UV/材質不変。
- gpt_eye_surface_trial.glb（会話添付、Git未登録）117466724 bytes / SHA-256 42e73a7bd09008f26e22d8b8525afd93d4324951923e1419242c59bf5e6909f7。gpt_eye_surface_comparison.png 509825 bytes / SHA-256 ec5658a69ada8645e7644d24bedc2487ffd240048e59aedc976f3dca4ec85f07。設計記録design.json。

## 未完・再開
- 法線残差集中箇所・目頭色境界・原画可視形状の整合。未溶接・未リグ、四角面化、まつ毛、原画双方向2%、共面接触、視線/瞬目、Blender/UE5未検証。正式制作のPython自動造形禁止維持。試作非採用。
