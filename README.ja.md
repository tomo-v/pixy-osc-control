# pixy-osc-control

[English](README.md) · **日本語**

Linux に接続した EMEET PIXY 1台（USB ID `328f:00c0`）を OSC/UDP で制御する実験用サービス。[MIT License](LICENSE)

```text
ブラウザ ─ HTTP POST /send ─ Python OSC 送信 ─┐
                                             ├ UDP 9000 → 検証 → V4L2 / hidraw → PIXY
Max [udpsend] ────────────────────────────────┘
```

## 起動

Python 3.11 以上と venv が必要です。Ubuntu で不足する場合は `sudo apt install python3-venv acl`。カメラ制御には Python 標準ライブラリを使います。OSC の依存は python-osc のみです。

```sh
git clone https://github.com/tomo-v/pixy-osc-control.git
cd pixy-osc-control
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -c 'from pixy import devices; print(list(devices()))'
```

表示された video と hidraw の両方に読み書き権限が必要です。以下は video0 と hidraw1 の場合の一時設定です。**機器番号を確認し、権限のない方だけ**に適用してください。再接続で番号や権限が変わります。

```sh
sudo setfacl -m "u:$USER:rw" /dev/hidraw1
sudo setfacl -m "u:$USER:rw" /dev/video0
```

デスクトップのアクティブユーザーに継続して HID アクセスを許可する場合は、以下の1行を管理者が `/etc/udev/rules.d/70-emeet-pixy.rules` に保存し、`sudo udevadm control --reload-rules` 後に再接続します。

```udev
SUBSYSTEM=="hidraw", ATTRS{idVendor}=="328f", ATTRS{idProduct}=="00c0", TAG+="uaccess"
```

```sh
.venv/bin/python server.py
```

PIXY を接続した Linux マシンのブラウザで [テスト画面](http://127.0.0.1:8080/) を開きます。ブラウザの優先言語が日本語なら日本語、それ以外では英語で表示します。言語の変更後は再読み込みしてください。OSC アドレスと診断ログは共通です。停止は Ctrl+C。USB 再接続後はサービスを再起動してください。カメラなしなら `--mock` で OSC の経路を試せます。ポート変更は `--port 9001 --http 8081`。

- まずプレビューを開始するか、別アプリで PIXY の映像を取得してください。待機中（mode 3）は追尾のオン・オフを判定できません。プレビューはブラウザ側のカメラを使い、映像・音声をサーバーへ送りません。別PCのブラウザからVMの映像を見る機能はありません。
- 手動 PTZ の前に AI 追尾をオフにします。モーターの可動域を確保し、小さな値から試してください。スライダーは離した時、数値欄は Enter またはフォーカス移動で送信します。
- 端末と GUI に TX（GUI 送信）、RX（UDP 受信）、READ（設定値一致）、CHECK（不一致・待機）、ERROR（失敗）を表示します。READ は物理的な移動完了を保証しません。GUI は直近80件を保持し、値は起動時と変更時、追尾・プライバシーは加えて約2秒ごとに読みます。

## Max/MSP からの操作

同梱の [pixy.maxpat](pixy.maxpat) を開き、メッセージをクリックします。既定の宛先は同一ホストです。別PCで Max を使う場合は、例えば VM の IP が 192.168.1.50 なら次のようにします。

1. VM で `.venv/bin/python server.py --bind 192.168.1.50` を起動します。
2. Max で送信先を `udpsend 192.168.1.50 9000` に変更します。GUI は引き続き VM の localhost のみです。
3. 例としてメッセージボックス `/pixy/pan 5` を [udpsend](https://docs.cycling74.com/reference/udpsend/) に接続してクリックし、RX と READ を確認します。数値入力なら `/pixy/pan $1` に接続できます。

UDP は認証なしです。信頼できるネットワークで送信元を制限してください。OSC の応答送信はありません。受信順に逐次処理し、バンドルの時刻指定は待ちません。HID の変更には約0.2秒以上かかります。連続送信は間引いてください。

## OSC 一覧

アドレスは各項目に `/pixy/` を付けます。引数は数値1個。整数と浮動小数に対応し、連続値は最も近い整数へ丸めます。スイッチや選択肢は整数値のみ。範囲外は拒否します。ON は 1、OFF は 0。

|項目|値・意味|
|---|---|
|pan / tilt|絶対角度 −150〜150 / −90〜90 度|
|zoom|100〜150 %|
|tracking|AI 人物追尾 ON/OFF|
|autofocus / focus|連続 AF ON/OFF / AF オフ時の手動ピント 0〜1023|
|target|0 自動、1 顔、2 上半身|
|gesture / privacy|ジェスチャー / プライバシー ON/OFF。プライバシー中の追尾変更は拒否。解除で通常モード|
|pan_speed / tilt_speed|各 1〜240 度/秒|
|hflip / vflip / autorotate|左右反転 / 上下反転 / 自動回転 ON/OFF|
|audio|1 ノイズ低減、2 ライブ、3 原音|
|brightness / contrast / saturation / hue / gamma / sharpness|各 0〜255|
|awb / temperature|自動ホワイトバランス ON/OFF / 自動オフ時 2300〜7500 K|
|autoexposure / exposure|自動露出 ON/OFF / 自動オフ時 1〜5000（100 µs 単位）|
|gain / frequency / backlight|ゲイン 0〜100 / 0 無効・1 50 Hz・2 60 Hz / 逆光補正 1〜2|

## 構成と検証

- [pixy.py](pixy.py) で USB 親デバイスを照合し、V4L2 ioctl と 32 バイトの HID レポートで操作します。追加機能は CONTROLS と V4L または HID に登録し、index.html の englishLabels に英語名を追加します。
- [server.py](server.py) に UDP 受信とローカル HTTP、[index.html](index.html) にブラウザ操作とログ表示をまとめました。
- `.venv/bin/python -m unittest -v` でカメラ不要のテストを実行します。
- Ubuntu 26.04 VM、USB パススルーの実機で PTZ、連続 AF、AI 追尾の設定変更と読み戻し、パン・チルトの位置応答を確認しました。人物の追従精度・合焦精度、追加設定全項目の変更、ブラウザ映像、Max 本体でのパッチ動作は未検証です。ファームウェアにより設定範囲や応答が異なる可能性があります。

プロトコル調査では [pixy-control](https://github.com/aronpc/pixy-control/blob/HEAD/helper/pixyd.py) と [emeet-pixyd](https://github.com/LarsArtmann/emeet-pixyd/blob/HEAD/hid.go) を参照しました。これらのプログラムのインストールは不要です。
