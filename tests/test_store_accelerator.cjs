const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

// Exercise the actual inline handlers without opening an installed client.
function checkPage(html) {
  assert.match(html, /onClick=\{handleStoreAcceleratorClick\}[^>]*className="store-cta/);
  assert.match(html, /onClick=\{launchStoreAccelerator\}[^>]*>\s*已下载，打开客户端/);
  assert.match(html, /id="store-launch-dialog-title"[^>]*>是否已安装 外星仔加速器 客户端？</);
  const handlers = html.match(/const handleStoreAcceleratorClick = [\s\S]+?(?=const goToDownloadPage = )/)[0];
  for (const [navigator, mobile] of [
    [{ userAgent: 'Mozilla/5.0 (Linux; Android 14) Mobile Safari/537.36' }, true],
    [{ userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_1 like Mac OS X)' }, true],
    [{ userAgent: 'Mozilla/5.0 (Phone; OpenHarmony 5.0)' }, true],
    [{ userAgent: 'Mozilla/5.0', userAgentData: { mobile: true } }, true],
    [{ userAgent: 'Macintosh', platform: 'MacIntel', maxTouchPoints: 5 }, true],
    [{ userAgent: 'Windows NT 10.0', userAgentData: { mobile: false }, maxTouchPoints: 10 }, false],
    [{ userAgent: 'Macintosh', platform: 'MacIntel', maxTouchPoints: 0 }, false],
    [{ userAgent: 'X11; Linux x86_64' }, false],
  ]) {
    const calls = [];
    const { handleStoreAcceleratorClick, launchStoreAccelerator } = vm.runInNewContext(
      handlers + '({handleStoreAcceleratorClick, launchStoreAccelerator})', {
        navigator, window: { innerWidth: mobile ? 920 : 360, location: { set href(url) { calls.push(url); } } },
        trackEvent() {}, setShowStoreLaunchDialog(value) { calls.push(value); },
      });
    handleStoreAcceleratorClick();
    assert.deepEqual(calls, [true], 'First click only opens the dialog: ' + navigator.userAgent);
    launchStoreAccelerator();
    const target = mobile ? 'etalien://et.com/acc?id=55' : 'etalien://et.com';
    assert.deepEqual(calls, [true, false, target], navigator.userAgent);
  }
}
for (const page of process.argv.length > 2 ? process.argv.slice(2) : ['xijiayi', 'freegametest'].map(x => path.join(__dirname, '../gameguide', x + '.html'))) {
  checkPage(fs.readFileSync(page, 'utf8'));
  console.log('8 accelerator routing cases passed:', path.basename(page));
}
