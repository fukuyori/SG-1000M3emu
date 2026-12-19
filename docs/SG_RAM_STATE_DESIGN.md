# SG追加RAMの状態保存・ローダー設計

2026-12-19、tque 3325。レモンの段階承認後、メインが[SG追加RAMの採用仕様](SG_RAM_COMPAT.md)を確定した。本書をその状態保存契約へ合わせた。実装・試験実行はまだ行っていない。参照資料の実測事実と、Castle上位ROMミラー等のソフトウェア互換方針は[参照調査](SG_RAM_REFERENCE.md)と採用仕様で区別する。

## 既存構成と変更の境界

| 項目 | 確認した現在の実装 | 新方式への注意 |
|---|---|---|
| WRAM | 8,192バイトのbackingを確保、SGは1KiB、SCは2KiB、SMSは8KiBをミラー | backingの確保量と、機種で見える容量を分ける |
| CART-RAM | 32,768バイトのbacking、旧SG/SCの小さいROMでは16KiBを$8000側に配置 | 既存の便宜的なRAMをCastle／Type Aの実機仕様と読み替えない |
| CART-RAM-SIZE | 既存ヘッダーの7属性の一つ | 内部WRAM容量の意味で流用しない |
| MAPPER | 非SMSでは現在0へ初期化 | 新SG方式を残すにはPROFILES-APPLYの非SMS分岐を見直す必要がある |
| ローダー | --mapperは現在SMS限定、SG/SCのROMは48KiB以下 | 新SG方式だけの許可と、方式別のROM上限をコピー前に検査する |
| .sav | mapper1だけ32KiBを読書き | 新SGの揮発RAMへ持ち込まない |
| 状態 | 形式7、body127,524バイト。WRAM8KiBとCART-RAM32KiBの全backingを保存済み | backingの流用だけでも、新しい構成の識別は必要 |

旧SG・SCのMAPPER0、既存のROM容量によるRAM配置、既存SMSのマッパーと状態互換を維持する。新SG対応を理由にSCへ追加RAMを適用しない。

## 容量と識別の契約

Castleと台湾Type Aは別のMAPPER-KINDで識別する。既存MAPPER0の動作をROM名や容量だけで差し替えない。

| 項目 | Castle互換 | 台湾Type A互換 |
|---|---|---|
| mapper／CLI | 9／sg-castle | 10／sg-taiwan-a |
| 機種・モデル | KIND0／MODEL0だけ | KIND0／MODEL0だけ |
| ROM本体 | ヘッダー除去後32,768バイトちょうど | ヘッダー除去後32,768バイトちょうど |
| 追加RAM | CART-RAM先頭8KiBを$8000〜$9FFFへ | CART-RAM先頭8KiBを$2000〜$3FFFへ |
| 本体RAM | WRAM先頭1KiBを$C000〜$FFFFへ反復 | WRAM先頭1KiBを$C000〜$FFFFへ反復 |
| ROMの残り | $0000〜$7FFF。$A000〜$BFFFはROM offset $2000〜$3FFF | RAM窓以外の$0000〜$BFFFを32KiB ROMで反復 |
| その他の状態 | MAPPER4バイト／BANKS3セルは未使用・初期0、LINKED0 | 同左 |

Castleの$A000側は固定MAMEのROMミラーを選ぶ互換方針であり、実機で測定した結果ではない。本体1KiBも全SG-II改版へ一般化しない。SC/SMSへ新方式を適用せず、サイズ違いを折返しで受け入れない。$FFFC〜$FFFFは本体RAMへの通常書込みであり、マッパーレジスターとして扱わない。

有効WRAM容量は新mapperから1KiBと一意に導く。保存ヘッダーに新しい容量セルや自由な可変容量を追加しない。CART-RAM-SIZEは8,192で構成を照合し、内部WRAM容量の意味へ流用しない。

本段階は既存WRAM8KiB、CART-RAM32KiBのbackingに収まるため、保存bodyは同じ長さで全域を保持する。新しい可変データを増やさない。将来これを超える別方式を追加する場合は、今回のmapperへ容量を足さず、別の構成・backing・保存レイアウトを設計する。

## 起動・リセット・復元

新しい追加RAMの電源初期値0は、再現性のためのプロジェクト方針とする。実機の電源直後の実測値とは呼ばない。承認した「powerで0、resetで保持」は次のように分ける。

- 新方式のMACHINE-START／F5では、有効な揮発RAMを0へ初期化する。既存コードのWRAM消去だけでは、CART-RAM backingを使う追加RAMのF5消去を実現できない。
- CPUリセットでは追加RAMを消さない。CPUリセットとMACHINE-STARTを同じ関数として扱わない。
- .state復元はファイル検査後にMACHINE-STARTしても、その後で保存RAMをコピーするため、保存時の内容を失わない。最後のページ再構築ではRAMを消去しない。
- 既存MAPPER0等のF5時のRAM保持・消去は、別の仕様変更として承認されない限りまとめて変えない。

現在LOAD-GAME内のCART-CLEARはCART-RAMも消すが、ROM読込時だけの消去に依存するとF5とリセットの区別を再現できない。新方式には明示したpower処理を置く。

## 形式8と固定V7

新しい可変セルを加えなくても、採用仕様どおり形式8を導入しV7-PARTSとPROFILE-V7?を固定する。bodyは形式7と同じ127,524バイトとし、形式7の旧SG構成と新たな追加RAM構成を区別する。

V7の受入domainは当時のSG/SCのMAPPER0、SMSの既存mapper1〜8、各MODEL/IO/VDP/FM/BOOTの有効な組合せ、既存のROM容量、CART-RAM-SIZEを固定する。現行のMAPPER-CHECKの許可範囲が広がっても、旧形式へ新SG方式を入れない。

| 読込先 | v1〜v7 | v8 |
|---|---|---|
| 当時の旧SG/SC | 形式ごとの既存条件で受入 | 同一構成を照合して受入 |
| 当時のSMS構成 | 形式ごとの既存条件で受入 | 同一構成を照合して受入 |
| 新Castle／Type A | 旧形式では拒否 | 新しいmapper・容量・ROM条件を照合して受入 |
| 別の追加RAM方式 | 旧形式で代用しない | mapper等が一致しなければ拒否 |

backing流用でbodyが同じ長さでも、versionと長さの組合せで判定する。旧v7ファイルのmapper、容量だけを改ざんして新方式と一致させても、固定V7 domainで拒否する。新方式同士の読替えも作らない。

新RAM配置を実行できないROM容量であることは、可能な限りCARTRIDGE!の既存ゲーム置換前、およびstateの機械初期化前の両方で検査する。現在のPROFILE predicatesには旧SGの「ROM32KiB以下ならCART-RAM16KiB」という条件も含まれている。新しい一般化関数へ置換して旧predicateを変えない。

## 拒否時の非破壊性

ファイル長、形式、magic、セル幅、ROMのサイズ・ハッシュ、実効構成、方式別ROM上限・RAM容量を検査するまでは機械を変更しない。既存のI/O・YM・音声・データバス検査も維持する。

RAM本体のバイト値は0である必要がなく、保存時の内容をそのまま戻す。RAM容量をbodyの任意値で決め、範囲外のホストアドレスへ写像しない。容量・ミラーは構成から導き、ページ表は保存されたホストポインターではなく再構築する。

失敗した新SGのLOAD-GAME／STATE-LOADの前後で、旧ゲームのRAM、CPU、VDP、音声、mapper、ページ接続、保存ファイル名と.savが不変であることを確認する。新方式では.savを読まず、保存・削除・変換もしない。

## ローダー変更の必要箇所

現在のCARTRIDGE!は、明示マッパーならmachine=2でなければ拒否し、非SMSならmapper0を選ぶ。PROFILES-APPLYも非SMSではmapper0へ戻す。新しい名前をMAPPER-NAMEへ足すだけでは動作しない。

マッパーの許可機種・ROMサイズ・RAM能力を検査する関数を明示し、SMS用の1〜8と新SG方式を分ける。既存の--sg/--sc/--sms、拡張子、--modelの優先順位は維持する。新方式と--sc／--smsの不適合は起動前に拒否し、既存の構成を勝手にSGへ変更しない。

ROM容量が現在のSG48KiB以内に収まるとしても、新方式に固有の厳しい上限が確認された場合はその条件を追加する。今回のSG追加RAMを理由にSMSの2MiB上限やZIP全体の上限を広げない。

## メインへ渡す検証計画

| 試験 | 期待値と目的 |
|---|---|
| 配置・境界 | 確定したRAM範囲の先頭・末尾、隣接ROM、ミラー、別backingとの独立性 |
| power/reset | 初期0、書込後のreset保持、F5で0、旧SG/SCは既存結果と一致 |
| 保存継続 | 同・別プロセスでRAM端と内部全体、CPU・画面・PCMの継続を照合 |
| 実履歴v7 | 現在の実チェックポイントから旧SG/SC・代表SMSのv7を生成し、形式8の旧構成で継続一致 |
| 旧形式偽装 | 正しい旧サイズのv1〜v7へ新SG mapper・容量を与えても、機械変更前に拒否 |
| 構成・容量破損 | 異なるSG方式、SC/SMS、無効なRAM量、上限超過ROM、magic/lengthの拒否と不変性 |
| ローダー | 生／ZIP、512ヘッダー、明示mapperと拡張子不一致、既存ゲームを保持した失敗 |
| .sav | 任意サイズの同名ファイルを読み込まず変更せず、新SGのRAMは.stateだけへ保存 |
| 既存回帰 | セガ・CM・MSX・multicart・FM・旧SG/SCの保存と全変数網羅 |

将来の実履歴baselineは形式7を実装したチェックポイントからメインが準備する。形式6以前のbaselineをv7移行の証拠として使わない。担当は設計文書だけを作成し、state.fsやruntime、試験、Git・tqueは変更していない。
