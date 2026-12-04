// node render.js <scene> <fmt> <out> [name] [--stills t1,t2,...]   (video: 20 s @ 30 fps, H.264)
const {chromium}=require('playwright');const {spawn}=require('child_process');
(async()=>{const [scene,fmt,out,name]=process.argv.slice(2);const si=process.argv.indexOf('--stills');const stills=si>0?process.argv[si+1].split(',').map(Number):null;
 const [W,H]=fmt==='main'?[3200,1000]:[1100,1500];
 const b=await chromium.launch({args:['--allow-file-access-from-files','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const p=await b.newPage({viewport:{width:W,height:H}});p.on('console',m=>{if(!m.text().includes('GPU stall'))console.log('[page]',m.text())});
 await p.goto(`file://${__dirname}/engine.html?scene=${scene}&fmt=${fmt}&name=${encodeURIComponent(name||'')}`);
 await p.waitForFunction(()=>window.READY===true,null,{timeout:60000});
 if(stills){for(const t of stills){await p.evaluate(t=>render(t),t);await p.screenshot({path:`${out}_${String(t).replace('.','p')}.jpg`,type:'jpeg',quality:90})}await b.close();return}
 const ff=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate','30','-i','-','-c:v','libx264','-preset','slow','-crf','14','-pix_fmt','yuv420p','-tune','film','-movflags','+faststart',out]);
 for(let f=0;f<600;f++){await p.evaluate(t=>render(t),f/30);const buf=await p.screenshot({type:'jpeg',quality:95});if(!ff.stdin.write(buf))await new Promise(r=>ff.stdin.once('drain',r))}
 ff.stdin.end();await new Promise(r=>ff.on('close',r));await b.close();console.log('done',out)})();
