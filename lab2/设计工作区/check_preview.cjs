const fs=require('node:fs');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const {chromium}=require('C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1111-574-0_26.1111.574.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/playwright');
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'});
  const page=await browser.newPage({viewport:{width:1440,height:1000}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto(pathToFileURL(path.resolve(__dirname,'../设计预览.html')).href);
  const umlCount=fs.readdirSync(path.resolve(__dirname,'../实验2_241220152_严书珩/UML')).filter(x=>x.endsWith('.puml')).length;
  const uiCount=JSON.parse(fs.readFileSync(path.join(__dirname,'ui_manifest.json'),'utf8')).length;
  const count=await page.locator('.navitem').count();
  if(count!==umlCount+uiCount)throw Error('Image count mismatch');
  for(let i=0;i<count;i++){
    await page.locator('.navitem').nth(i).click();
    await page.waitForFunction(()=>document.getElementById('image').complete&&document.getElementById('image').naturalWidth>0);
  }
  await page.getByRole('button',{name:'UML',exact:true}).click();
  if(await page.locator('.navitem:visible').count()!==umlCount)throw Error('UML filter mismatch');
  await page.getByRole('button',{name:'UI',exact:true}).click();
  if(await page.locator('.navitem:visible').count()!==uiCount)throw Error('UI filter mismatch');
  await page.keyboard.press('ArrowRight');
  if(!(await page.locator('#title').textContent()).startsWith('UI02'))throw Error('Keyboard navigation mismatch');
  if(errors.length)throw Error(errors.join('\n'));
  const output={images_loaded:count,uml_filter:umlCount,ui_filter:uiCount,keyboard_navigation:'passed',javascript_errors:errors};
  fs.writeFileSync(path.join(__dirname,'检查','预览检查.json'),JSON.stringify(output,null,2));
  await browser.close();console.log(JSON.stringify(output));
})().catch(e=>{console.error(e);process.exit(1);});
