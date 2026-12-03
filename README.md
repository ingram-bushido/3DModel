# 3DModel — 現在の引き継ぎ

## 現況（2026-12-03 JST）
- **工程00合格（基準設計）。工程01着手許可、工程02以降は禁止。** GPTは設計・指示・独立合否判定、MuseはBlender実装・描画・検証・返却。AGENTS.mdが恒久仕様、working/task.mdが現行指示。
- 現行タスク: STAGE01-EYES-001 revision 1 / READY（指示コミットb7e3060）。rev3基準はmuse-work 05b5bb7 を参照。旧候補再監査・登録やり直し不要。
- 唯一の制作入力: original/model.glb（117284996 bytes / SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da）。旧working/character.blend、working/diagnostic.glb、旧参照GLB、eyes_splitは不採用比較資料・変更禁止。新編集正本working/character_rebase.blend、必要なGLBはworking/diagnostic_rebase.glb。まだ未作成。

## 採用基準・独立確認
- GPTは添付原本GLB・4原画のSHA-256一致を再確認。GLBは9メッシュ・67ジョイント・39画像・6 weightsアニメーション。Icosphereは原本に存在しない。原画方向・ハッシュはtask.md参照。
- rev3の3120px/m正投影登録を固定。角度/du/dv: 正面0/1252.7096/3285.2456、左90/1183.4812/3266.0404、右-90/1308.5188/3260.7904、背180/1241.67008/3251.00496。GPTのカメラ/投影式再計算で全4方向記録点の座標差0.05px以内。頭部比0.366/0.369。頭部輪郭平均/最大mm: 正面2.49/6.12、左1.78/4.76、右2.27/5.17、背3.45/11.58。
- 原本皮膚採用。眼球殻・まつ毛土台は暫定、まぶたは再構築候補。左右各2720面の編集候補と候補外830/832面は原本GLBプリミティブ面数と一致。候補全面編集不可。境界486辺/頂点、非対象皮膚、候補外層、身体・67骨・ウェイト・逆バインド行列・UV/モーフ・4K原本画像を保護。

## 工程01・再開点
- 原本を新規Blenderシーンに読み込み、保護基準を実データで保存。独立パーツから構築し、開口・白目支持曲面・虹彩・まぶた・上まつ毛を原画に合わせる。候補面は可視性/深度/接続を照合してから最小範囲のみ編集。コードは平均Y最大を選び、-Y正面カメラに対するfront-mostという説明は誤り。最外面と断定しない。内側層を変更しない。
- 目元虹彩平均誤差mm 正面R2.34/L2.67、左側面0.99/右2.41。暗色成分は開口の代理指標。実開口・白目・まつ毛境界を分離し、固定登録で全顔/目元を評価。左右側面鼻側白目・目尻丸み・頬保護を重視。工程01の2%目標は未達。工程00合格は形状・動作合格ではない。
- 固定返却: working/muse_result.json、working/comparison.png、scripts/muse_stage01.py、作業モデル。muse-work保存・再取得・ハッシュ照合。基準audit script保持。モデル編集はMuseのみ。

## 基準返却識別・未検証
- rev3: muse-work 05b5bb7 / 入力main a1695df / JSON blob b2b38ccebb8b0e3a9a8f751b4a725eb12ce2b434 / script blob 3ad6dd31a4fc5a3ead2a4b9c2b9bad97408a4e3e / PNG commit 234db4b、Muse報告SHA 464e318017c3c50da1ac84a1ad5a47d06c14fed3ee40d601c0128c03b3117462。GPTはJSON・コードと添付比較画像2枚を審査済み。元PNGのGPT独立SHA・Blender再実行は未検証。
- phase4の最終JSON生成実装あり。ただしリモートJSONは配列ラッパー、前後SHA自動記録不足、全工程バイト再現はMuse報告のみ。次回返却で整合を修正し登録再作業は不要。内側層の役割・動的品質・UE5は未検証。過去記録はGit履歴のみ。
