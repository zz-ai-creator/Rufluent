'use strict';
const fs=require('node:fs');
const decoder=new TextDecoder('utf-8',{fatal:true});
function decode(bytes,source){
 try{return decoder.decode(bytes)}
 catch(cause){throw new Error('Invalid UTF-8 in '+source,{cause})}
}
function read(file){return decode(fs.readFileSync(file),file)}
function json(file){return JSON.parse(read(file))}
module.exports={read,json,decode};
async function* lines(input,source='stdin'){
 const stream=new TextDecoder('utf-8',{fatal:true});
 let pending='';
 function chunk(bytes,more){
  try{return stream.decode(bytes,{stream:more})}
  catch(cause){throw new Error('Invalid UTF-8 in '+source,{cause})}
 }
 for await(const bytes of input){
  pending+=chunk(bytes,true);
  let end;
  while((end=pending.indexOf('\n'))>=0){
   yield pending.slice(0,end).replace(/\r$/,'');
   pending=pending.slice(end+1);
  }
 }
 pending+=chunk(undefined,false);
 if(pending)yield pending;
}
module.exports.lines=lines;
