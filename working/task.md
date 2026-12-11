# GPT直接作業（固定パス）
- task_id: STAGE01-EYES-001
- revision: 36（保存GLB rev33）
- subtask: R-EYE-RESET-R00-P3
- 状態: GPT_R00_P3_CE2_EXACT_GEOMETRY_ALPHA_REPLAY_SECTION_TRIAL_REJECTED
- 更新: 2026-12-11 JST

## 正本・保護
- AGENTS.md / design.json incremental_checkpoint.full_redesign を適用。P0/P1/P2 CPU方式検証済み、再審査不要。P3/R00/工程01未合格。原本/primitive0/頬/鼻/こめかみ/非対象/67骨/保護属性/固定登録/元画像/アクション/正式BLEND保護。第四部品、参考直接流用、R01/Muse/工程02以降禁止。
- rev33 117608464 bytes SHA-256 5f0ad60397f67a937e131473480d64f8fa7c8281f7ede9fa947bf26476fc1bea は旧保存モデル、現行試作への代用禁止。原本 SHA-256 a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da、参考GLB 57767472 bytes SHA-256 2889c7f43f87bcf2eb2593a5ca9a6bb5a99133aeab29087a6fc4f933425c8281。毎回実体照合、rev33不在ならstorage.automatic_handoff.checkpointの正本復元、参考不在ならreference_access。

## 現行試作・復元
- 修正前基準はC＋E2（C眼部153v/128quad＋既存顔連続面、E2まつ毛30v/20quad、Dまぶた35v/24quad、楕円一体描画）。非公開UTF-8正本 ce2_checkpoint_utf8.txt 634265 bytes SHA-256 1afbdfc74c44c1871c4104b4716de743819ac546507af529f23379aef7fae787。取得/復号/全SHAはdesign.json incremental_checkpoint.full_redesign.r00_layout_result.last_visual_trial.utf8_checkpoint。本文・ZIP全3メンバー・NPZ全13配列・原画注記と旧比較画像はfunctions.execで実取得照合済み。旧ZIP直接取得反復、巨大符号化データ展開、公開GitHubへの実体掲載禁止。
- 今回は保存コードの該当行と原本実体から12/13 NPY配列をPython環境で完全復元、各SHA-256一致。皮膚、眼部/まつ毛/まぶたの形状と面、まつ毛・まぶたRGBA。旧E2の全体深度補正の欠落を解消。固定登録・実姿勢・画素深度・実透過で正面眼16042/まつ毛11684、側面眼6515/まつ毛4748の可視ID数一致。詳細な手順・各配列SHA・ローカルパスはdesign.json r00_layout_result.current_geometry_alpha_recovery。虹彩RGBAは非公開側で実データ照合済み、Python移送未完。完全RGB再現とは扱わず、楕円領域の解析はID診断限定。ローカル実行コード・配列残存は次回確認。実体不在なら保存コード該当行から復元し、12配列SHAと基準ID数を照合する。
- UTF-8本体のPythonへの直接コピーは不可視エラーで未実証。完全RGB比較には正本虹彩を取得し、正本の復元手順で再現する。代替虹彩生成・旧rev33の現行試作への代用禁止。ユーザー再添付要求不要。

## 今回の判定・次の作業
- 実形状から側面の白目配置を検証し、断面を一体変更する一案を試作。正面眼輪郭は完全維持、側面こめかみ側白目（楕円領域解析）190→1747px、鼻側2187→53px。ただし正面まつ毛11684→8344px、まつ毛/皮膚258交差面ペア（描画領域サンプル147）、まぶた/皮膚128、皮膚隣接面90度超0→4。案は不採用。正本C＋E2を保持し、同案の反復や局所持上げ禁止。design.json r00_layout_result.current_section_diagnostic に式・実測・不採用理由・再開点。
- 次の単一診断は眼部外側の断面と独立まつ毛/まぶたの板全体の曲率・配置を整合させる構造検証。皮膚/眼部形状の整合、正面描画形状維持、交差防止、保護範囲、面品質を同時判定。参考GLBは手法のみ、原画に十分近づけ大きく変えない。ユーザー赤/青実注記を参照、実投影・α・遮蔽・可視輪郭・物理メッシュ枠をPython直接表示。正式面品質/閉眼/視線/反対眼/Blender/GPU/連続動作未合格・未検証。正式工程移行禁止。

## 保存
- 非公開UTF-8正本、旧ZIP、旧比較、注記、Dropbox旧固定/一時比較保全。今回の12配列と診断コード・比較画像はローカルのみ、候補は一時保存・不採用。GitHub design.json に復元法・ハッシュ・試験結果を固定記録。新正式GLBなし、原本/正式モデル変更なし。完全引き継ぎは未達。
