# Maintainer: Helwan Linux team
pkgname=hel-blocks
pkgver=2.0.0
pkgrel=1
pkgdesc="A falling-blocks game with a Helwan Linux theme."
arch=('any')
url="https://github.com/helwan-linux/Helwan-Blocks"
license=('MIT')
depends=('python' 'python-pygame')
optdepends=('python-arabic-reshaper: Arabic UI language'
            'python-bidi: Arabic UI language'
            'ttf-dejavu: fonts with Arabic glyphs')
source=("git+${url}.git#branch=main")
sha256sums=('SKIP')

package() {
  cd "$srcdir/Helwan-Blocks"
  install -d "$pkgdir/usr/share/$pkgname"
  cp -r hel-block-game/* "$pkgdir/usr/share/$pkgname/"
  chmod +x "$pkgdir/usr/share/$pkgname/main.py"

  install -d "$pkgdir/usr/bin"
  printf '#!/bin/sh\nexec python3 /usr/share/%s/main.py "$@"\n' "$pkgname" > "$pkgdir/usr/bin/hel-blocks"
  chmod 755 "$pkgdir/usr/bin/hel-blocks"

  install -Dm644 hel-block-game/helwan-blocks.desktop \
    "$pkgdir/usr/share/applications/helwan-blocks.desktop"
}
