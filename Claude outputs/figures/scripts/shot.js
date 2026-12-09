const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({deviceScaleFactor:3});
await p.goto('file://'+process.argv[2]);await p.waitForTimeout(500);
await (await p.$('#fig')).screenshot({path:process.argv[3]});await b.close();})();
