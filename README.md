# 3DModel — 現在の引き継ぎ

## 現況（2026-12-11 JST）
- STAGE01-EYES-001 revision36 / R00-P3、保存GLB rev33。P0/P1/P2 CPU方式検証済み、R00/工程01未合格。参考GLBは手法のみ、原画の外観を大きく変えず十分近づける。100%一致不要。白目+楕円虹彩一体曲面、独立広面まつ毛MASK/まぶたBLEND。側面で白目がまつ毛の後ろに引っ込む問題が未解決。
- ユーザー自身の赤（まつ毛）・青（眼部）正面/側面注記画像を非公開復元チェックポイントへ保存、再取得SHA一致確認。design.json incremental_checkpoint.full_redesign.r00_layout_result.user_visual_guide のpage_id/referenceで実画像確認（10422 bytes、SHA-256 2e24ff4fbf7af63c45e21c7c1974826f4543ce8557bea829d7dd886400e51a7f）。青を虹彩だけと混同しない。完全一致・隠れた輪郭断定禁止。今回別チャットから参照応答・サイズ/SHA一致確認。ただし画素返却なし、raw_file取得は不可視エラー。実画像の比較未実施。
- C単体構造成立性はGit 51aea314bc0677196ccf6fa552299fa4f66b932d の診断履歴。外観正式採用なし、D/E2統合案不採用。生成赤青線画は実測でない。Gは旧ノード・独立虹彩・誤投影・姿勢/顔遮蔽なしのため無効。数値や報告を引き継がない。正式モデル未変更。
- 今回原本・完全復元rev33を固定登録の正面/左右側面でCPU診断投影（実姿勢/morph/skin/UV/α/画素深度/顔遮蔽）。鼻方向と上下写像確認。青=可視眼material33、赤=可視まつ毛自由端material37のみ、根元material36は皮膚アトラス共用で完全な赤輪郭未抽出。比較は /mnt/data/comparison.png（2400×1262、826885 bytes、SHA-256 bf7ee4cf8b1d11534a29b498037dd099546e733527c1eaa079e0f917099cbe24）。実注記画素取得・完全輪郭分離・同固定投影比較から再開。ユーザー指定の形状と位置関係に沿う一貫した構造診断を進める。P0〜P2再審査・原画完全一致強制・局所反復・参考直接流用・第4部品禁止。閉眼/視線/面品質/正式Blender/GPU/反対眼/動作未合格・未検証。R01/Muse・工程02以降禁止。

## 実体・保護
- rev33 Dropbox /3DModel/character.glb 117608464 bytes SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea。原本 SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da。参考GLB 57767472 bytes SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281。今回非公開コードの20418 bytes/SHA完全一致を確認して実行、/mnt/data/character.glb のrev33サイズ/SHA完全一致。原本/参考/4原画SHA一致。毎回実体照合、次の実行開始時にdesign.json incremental_checkpoint.storage.automatic_handoff.checkpointから完全復元、参考不在ならfull_redesign.reference_access。今回参考はユーザー添付実体で確認。
- 原本/primitive0/頬/鼻/こめかみ/非対象/正式BLEND/67骨/保護属性/元画像/アクション/固定登録維持。3120px/m、θ/du/dv 正面0/1252.7096/3273.2382、左90/1183.4812/3273.2382、右-90/1308.5188/3273.2382、背180/1241.67008/3264.2382。
- ユーザー注記画像と復元コードの非公開参照不変。Dropbox固定・一時比較保持、上書き未実施。今回診断比較と実行コードはローカルのみ、モデル形状変更なし。design.json baseline_projection_current に結果と阻害要因を記録。
