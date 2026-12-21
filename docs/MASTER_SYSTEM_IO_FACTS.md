# 段階4：I/O資料と実装境界

2026-12-19、tque 3231。公開資料の調査であり、この文書自体は実機試験の結果ではない。従来仕様は[機種仕様](MASTER_SYSTEM_SPEC.md)を参照。以下は公式マニュアル、基板調査者の一次報告、編集された技術資料を区別する。他エミュレーターのソース・BIOS本体は参照していない。

## 機種の区別

日本SMSの315-5297、主に海外SMS1の315-5216、主に海外SMS2の315-5237を区別する。海外本体名とチップには例外がある。Mark IIIは専用I/Oチップでなく個別ロジックである。[SMS I/O Controller Chips](https://www.smspower.org/Development/SMSIOControllerChips)

## 確認できた制御と読み戻し

- SMSの$3Fは上位4ビットがBTH/BTR/ATH/ATRの出力値、下位4ビットが同じ順の方向（1=input）。$DCはpad Aとpad Bの上・下、$DDはpad Bの残りとTH・CONT・resetを返す。海外機の$3Fは$01..$3Fの奇数、$DC/$DDは$C0..$FFの偶数／奇数へミラーする。この記載はMark IIIには適用されない。[Peripheral Ports](https://www.smspower.org/Development/PeripheralPorts)
- resetはCPUのRESETではなくソフトがポーリングする入力。Mark III・日本SMS・SMS2にはボタンがなく非押下を返す。[Reset Button](https://www.smspower.org/Development/ResetButton)
- 日本SMSのTHはinputなら端子の状態を返し、未接続ならpull-upで1。outputなら$DD bits7/6は実際の出力値によらず0。$3E/$3Fの書込先はそれぞれそのアドレスだけ。パッド読出しは$C0/$C1と$DC/$DDだけで、それ以外へのミラーはない。$DD bit4のpin62は未接続でhigh、bit5は常時1との測定報告。これは2014年の基板写真からの推定より後の実測である。[Charles MacDonald、2016-05-07および05-31](https://www.smspower.org/forums/15878-SG1000IISEGAMARKIIIAndJAPSMSSchematic)

## $3Eの切り離しと資料の相違

海外315-5237の基板調査では$3E bit2のセットにより$C0..$FFのパッド範囲を解放する。$3F・PSG・VDP・カウンター全部の停止という意味ではない。JYDSを出力とする最初の投稿は、後続で入力と訂正された。[315-5237 Technical、2005-12-21/22](https://www.smspower.org/forums/7981-3155237TechnicalLong)

日本SMSについては2016-05-31の同じ一次報告が「bit2をクリアしてパッドを無効」と記す。一般のactive-low enable表（bit2セットで無効）と極性が異なる。$F2はパッド無効でも読めるとの報告はあるが、**日本版のbit2極性は未確定**として扱う。海外の式をそのまま日本版へ移して実機再現とは呼ばない。内部モデル8は接続済みの起動方針$A8（bit2=0）に限定し、bit2をセットする書込は制御ラッチ・メモリーマップの変更前に`UNSUPPORTED-JP-IO-CONTROL`（-4626）で拒否する。この制限は実機の極性を確定したという意味ではない。[日本SMS調査](https://www.smspower.org/forums/15878-SG1000IISEGAMARKIIIAndJAPSMSSchematic)、[Port $3E](https://www.smspower.org/Development/Port3E)

## オープンバス

I/O一覧は$00..$3Fの読出しをSMS1=open bus、SMS2=$FFとする。しかし2026-02-10のsverxのSMS2実機試験では、旧Krikzz EverdriveとRaphnetカートリッジの両方で`IN A,(C)`の読出しが$78となった。さらに翌02-11の4種類の読出しを64回繰り返す試験では、同じ2本でもROM／RAM実行により結果が異なり、無効化した$C0..$FFも一律$FFにはならなかった。SMS2だから一律$FFとは確定できない。従来compatの$FFは互換動作として維持し、新構成の未接続読出しには根拠のない固定値やBUS-BYTEを流用しない。[I/O Port Map](https://www.smspower.org/Development/IOPortMap)、[sverx、2026-02-10/11](https://www.smspower.org/forums/20749-DetectingGameGearVsMasterSystemInCode)

## Mark IIIと未解決事項

- 3336の追加調査でEnriのMark III本文・I/O図はDD7/6を1、Esraelの171-5304図は0とする相違を確認。どちらもmux入力配線を根拠にする。基板差・誤記は未確定。当時のIO7はEsrael図を選んでDD7/6=0とした。2026-12-21にMacDonaldの「Sega Mark-III Hardware Notes」（未接続の74LS入力がHighに浮き1を返す）を確認し、IO7のDD7/6を1へ変更した。実機で読んだ記録は依然ない。[両図の照合と判別条件](MASTER_SYSTEM_MARK3_CONTROL_RESEARCH.md#dd76の新しい資料相違)を参照。
- TH端子がGNDであることと、CPUから読んだ$DDの未使用ビットが0になることは別の事実。前者だけから後者を決めない。Peripheral Ports自身がMark III非適用と明記する。
- Mark IIIはカートリッジのVCCブリッジでカードを無効にする。SMSのソフトウェアによるslot enableを丸ごと移植しない。[Port $3E](https://www.smspower.org/Development/Port3E)
- 回路図作者Esraelは2016-01-17に実基板の配線から作図し、完全性は保証しないと記す。基盤実装時は添付画像を確認できなかったが、後続の3246で取得して配線を目視照合した。図から確認できた範囲は下記に分ける。[回路図と調査経緯](https://www.smspower.org/forums/15878-SG1000IISEGAMARKIIIAndJAPSMSSchematic)
- 公式資料の表題はMark IIIでも、BIOSとreset buttonを説明するため、日本のMark III実基板と同一だと断定しない。[SMS Official Docs](https://www.smspower.org/Development/SMSOfficialDocs)
- 日本SMSのHカウンターは同スレッド2016-05-21のCharles MacDonaldの実測で、FluBBa試験のTH 0→1を含む全ケースがOKと報告されている。既存の0→1ラッチを使用する根拠にはなるが、今回の物理TH入力・周辺機器・完全なラッチ時刻は未検証。従来の行内時刻の近似は維持する。

### 追加調査（2026-12-19、tque 3246）

日本SMSのbit2は依然未確定である。Charles MacDonaldの2016-05-31投稿（2016-06-12編集）を再確認したが、パッドを無効にする操作はbit2のクリアと記されている。今回、これを訂正する一次報告や、相反する結果を同一条件で比較できる測定ログは確認できなかった。一般表との相違を誤記と決めつけず、既存の制限を解除する根拠にはしない。[該当投稿](https://www.smspower.org/forums/15878-SG1000IISEGAMARKIIIAndJAPSMSSchematic)

Mark IIIのスロット制御については別の実機報告がある。bsittlerは2018-11-10にSMS Test Suite 0.26がMark IIIをGame Gearと誤判定すると報告した。テスト作者sverxは2018-11-12に、ROMの256バイトをRAMへコピーし、$3Eでカード・カートリッジ・拡張スロットを無効化した後にROMの値と比較する手順を説明している。作者はMark IIIのハードウェアによるスロット選択を、この結果の説明として挙げた。bsittlerは修正版について2018-11-17と11-26の報告で、Mark IIIおよび日本版SMSを含む実機の機種判定結果を確認している。[SMS Test Suiteの実機報告と作者の説明](https://www.smspower.org/forums/17116-SMSTestSuite?start=100)

この報告は、Mark IIIのスロット切替に海外SMSの$3Eによる切り離しをそのまま適用しない根拠を補強する。一方、$3EのRAM用bit4やI/O用bit2、$3F、$DDの未使用ビットまで無効・固定と判断する材料ではない。テストの判定結果と、各信号の回路上の機能を分けて扱う。

極性や配線は利用者の好みで選ぶ仕様ではなく、追加の技術検証が必要な事項である。未実施の診断手順は[実機診断計画](MASTER_SYSTEM_IO_HARDWARE_TEST.md)に整理した。診断ROMの実装と実機での測定は行っていない。

### 回路図画像の照合（2026-12-19、3246の続き）

同じ一次投稿の添付を取得し、メインと別担当がそれぞれ画像を目視して配線を照合した。これは回路図の内容確認であり、実基板の導通や信号を測定した結果ではない。作者の完全性に関する留保も維持する。

- [Mark III図・添付9904](https://www.smspower.org/forums/download.php?id=9904)：IC8／IC9のMB74LS257でパッドの入力群を多重化し、A0で選択する。有効化はIC10側の`!KBSEL`／`!RD`を扱う経路から入る。
- 同図のIC9のB側では、D4へCONTとプルアップ、D5へVCC、D6／D7へGNDが接続されている。TH端子がGNDという説明だけからデータビットを推測したのではなく、読出し用マルチプレクサーの配線を追った結果である。
- 同図のパッド回路には、海外SMSのように$3Fで方向・出力値を保持するI/Oコントローラーが描かれていない。海外のTH制御やreset入力の式をそのままMark IIIへ適用する根拠にはしない。ただし、これだけでVDP内部を含む全ポートの作用を測定済みにはしない。
- [日本版SMS図・添付10454](https://www.smspower.org/forums/download.php?id=10454)：アドレス・データ・パッド線が315-5297へ接続され、ポート制御の内部回路は描かれていない。この外線図から$3E bit2の極性は確定できない。

私的な参照コピーは`.work/mastersystem-bus/`内のみ。Mark III図のSHA-256は`6b2b3f52f47bb612f98e09101edf01e0465a7d873fd77fc931ca7288c061c1e9`、日本版SMS図は`bc52abc85647a1f14f904480a072a87c22c0bbf3212929694132e4c659cd8b42`。画像をリポジトリへ転載しない。

Mark IIIの接続事実は前進したが、実装・起動方針・動作試験は未完了。日本版bit2の保護は維持する。後続の確認でレモンには実機環境がないと分かったため、3246を保留し、独立したFM準備を先行した。環境や起動媒体を推測して診断ROMを作らない。

## 基盤実装時の境界と後続の近似

内部実験モデル6/7/8は海外early／海外late／日本I/Oの確認済み部分を分ける。公開CLIの実機プリセットは有効にしない。未接続バスは明示的な未対応エラーとし、完全なハードウェアモデルと称さない。日本bit2極性とMark IIIの制御は別途確認が必要。旧モデル0/4/5の動作と状態互換は維持する。

後続の[承認済みバス近似](MASTER_SYSTEM_BUS_RESULT.md)は、別構成9/10/11で保持値を返す設計を追加した。これは再現範囲の選択であり、日本版のbit2極性やMark IIIの配線が解明されたという新たな実機根拠にはしない。
