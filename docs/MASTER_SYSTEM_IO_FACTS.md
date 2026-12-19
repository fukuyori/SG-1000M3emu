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

- TH端子がGNDであることと、CPUから読んだ$DDの未使用ビットが0になることは別の事実。前者だけから後者を決めない。Peripheral Ports自身がMark III非適用と明記する。
- Mark IIIはカートリッジのVCCブリッジでカードを無効にする。SMSのソフトウェアによるslot enableを丸ごと移植しない。[Port $3E](https://www.smspower.org/Development/Port3E)
- 回路図作者Esraelは2016-01-17に実基板の配線から作図し、完全性は保証しないと記す。添付画像の取得を試みたが今回は内容を確認できていない。Mark IIIの$3E各ビット・$3F・$DD未使用ビットは未解決。[回路図と調査経緯](https://www.smspower.org/forums/15878-SG1000IISEGAMARKIIIAndJAPSMSSchematic)
- 公式資料の表題はMark IIIでも、BIOSとreset buttonを説明するため、日本のMark III実基板と同一だと断定しない。[SMS Official Docs](https://www.smspower.org/Development/SMSOfficialDocs)
- 日本SMSのHカウンターは同スレッド2016-05-21のCharles MacDonaldの実測で、FluBBa試験のTH 0→1を含む全ケースがOKと報告されている。既存の0→1ラッチを使用する根拠にはなるが、今回の物理TH入力・周辺機器・完全なラッチ時刻は未検証。従来の行内時刻の近似は維持する。

## 今回の実装境界

内部実験モデル6/7/8は海外early／海外late／日本I/Oの確認済み部分を分ける。公開CLIの実機プリセットは有効にしない。未接続バスは明示的な未対応エラーとし、完全なハードウェアモデルと称さない。日本bit2極性とMark IIIの制御は別途確認が必要。旧モデル0/4/5の動作と状態互換は維持する。
