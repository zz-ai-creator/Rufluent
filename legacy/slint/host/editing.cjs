// UTF-8 span for RTextEditing.emoji-backspace. Preserve native scalar
// deletion for combining accents outside emoji sequences.
const clusters=new Intl.Segmenter('und',{granularity:'grapheme'});
function emojiBackspace(value,caret){
 if(caret<2 || caret>65535)return 0;
 const bytes=Buffer.from(value);
 if(caret>bytes.length || bytes[caret-1]<128 || (bytes[caret]&192)===128)return 0;
 const prefix=bytes.toString('utf8',0,caret);
 // A trailing joiner has no following emoji to bind.
 if(prefix.endsWith('\u200d'))return 3;
 const {segment}=clusters.segment(prefix).containing(prefix.length-1);
 return /[\u200d\ufe0f\u20e3\u{1f3fb}-\u{1f3ff}\u{1f1e6}-\u{1f1ff}\u{e007f}]/u.test(segment) && [...segment].length>1 ? Buffer.byteLength(segment) : 0;
}
function graphemeSpan(value,caret,forward){
 const bytes=Buffer.from(value);
 if(bytes.length>65535 || caret<0 || caret>bytes.length || (bytes[caret]&192)===128)return 0;
 const index=bytes.toString('utf8',0,caret).length;
 const part=clusters.segment(value).containing(forward?index:index-1);
 if(!part)return 0;
 const edge=forward?part.index+part.segment.length:part.index;
 return Math.abs(Buffer.byteLength(value.slice(0,edge))-caret);
}
// Compare the two caret positions, using the final character at EOF.
// A boundary between opposing runs falls back to the paragraph direction.
function oppositeRun(value,rtl,start,end){
 const bytes=Buffer.from(value);
 if(start<0 || end<=start || end>bytes.length)return false;
 const strong=c=>{
  if(!/[\p{L}\p{Nd}]/u.test(c))return undefined;
  return /\p{L}/u.test(c)&&/[\p{Script=Hebrew}\p{Script=Arabic}\p{Script=Syriac}\p{Script=Thaana}\p{Script=Nko}\p{Script=Adlam}]/u.test(c);
 };
 const at=offset=>{
  const before=bytes.toString('utf8',0,offset);
  const after=bytes.toString('utf8',offset);
  const c=after?String.fromCodePoint(after.codePointAt(0)):[...before].at(-1);
  const direct=strong(c);
  if(direct!==undefined)return direct;
  // Neutral symbols between two equal strong directions inherit that run.
  const left=[...before].reverse().find(ch=>strong(ch)!==undefined);
  const right=[...after].find(ch=>strong(ch)!==undefined);
  return left && right && strong(left)===strong(right)?strong(left):rtl;
 };
 return at(start)!==rtl && at(end)!==rtl;
}
// DOM maxlength counts UTF-16 units. Slint's caret is a UTF-8 byte offset.
function limitEdit(previous,next,caret,limit,start){
 const unchanged={clipped:false,text:next,caret};
 if(limit<0 || next.length<=limit)return unchanged;
 const bytes=Buffer.from(next);
 const offset=Math.min(bytes.length,Math.max(0,caret));
 const suffix=bytes.subarray(offset).toString();
 const head=bytes.subarray(0,offset).toString();
 if(!previous.endsWith(suffix)||head+suffix!==next)return unchanged;
 let prefix='';
 for(const ch of head){
  if(prefix.length+ch.length+suffix.length>limit)break;
  prefix+=ch;
 }
 if(previous.length>limit){
  const oldHead=previous.slice(0,previous.length-suffix.length);
  if(start<0)return unchanged;
  const retained=Buffer.from(oldHead).subarray(0,start).toString();
  if(!head.startsWith(retained))return unchanged;
  if(retained.length>=prefix.length)prefix=retained;
 }
 return {clipped:true,text:prefix+suffix,caret:Buffer.byteLength(prefix)};
}
// Chromium advances by the original UTF-16 commit length, including CRLF pairs.
function commitAdvance(value,caret,source){
 const units=source.length-source.replaceAll('\r\n','\n').length;
 if(!units)return 0;
 const bytes=Buffer.from(value);
 if(caret<0||caret>bytes.length||(bytes[caret]&192)===128)return 0;
 let used=0,advance=0;
 for(const ch of bytes.toString('utf8',caret)){
  if(used>=units)break;
  used+=ch.length;
  advance+=Buffer.byteLength(ch);
 }
 return advance;
}
let lastPattern, compiled;
function patternMismatch(pattern,value){
 if(!value)return false;
 if(pattern!==lastPattern){
  lastPattern=pattern;
  compiled=undefined;
  try{
   // Validate before grouping so unmatched parentheses cannot close the wrapper.
   new RegExp(pattern,'v');
   compiled=new RegExp('^(?:'+pattern+')$','v');
  }catch(error){if(!(error instanceof SyntaxError))throw error}
 }
 return !!compiled&&!compiled.test(value);
}
module.exports={patternMismatch,commitAdvance,utf16Length:text=>text.length,limitEdit,emojiBackspace,graphemeSpan,oppositeRun};
