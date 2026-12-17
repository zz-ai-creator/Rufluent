const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const {chromium}=require('playwright-core');
const {patternMismatch}=require('../host/editing.cjs');
const path=require('node:path');
const rules=['','a','a|b','a|ab','[a-z]+','^a$','a{1,3}','^\\d{2}$','\\w+','\\s+',
 '(?<part>[a-z]+)\\k<part>','(.)\\1','(?=.{2}$).+','(?!a).+','.(?<=a)b',
 '\\p{Letter}+','\\p{Script=Han}+','\\p{Emoji}','\\p{ASCII}+','\\P{ASCII}+',
 '[\\p{Letter}&&\\p{ASCII}]+','[\\p{L}--[aeiou]]+','[\\q{ab|CD|中}]',
 '.', '..','\\u{1F642}','\\uD83D\\uDE42','[\\u{1F600}-\\u{1F64F}]',
 '[a\\-z]','[()]','[-a]','[a-]','[a/b]','[a|b]','[a&&b]','[a--b]','[','(','a{3,1}','a)|(?:b','\\p{Bogus}','\\8','\\q'];
rules.push('[a&&[ab]]','[[a-z]--[a-c]]','[[a-z]&&[^b]]','[\\q{a|ab}]b','[\\q{🙂|🙂🙂}]',
 '[a&&b--c]','[a++b]','[a!!b]','[a##b]','[a~~b]','[a\\\\b]','[a\\|b]',
 '\\u{110000}','\\xZZ','\\k<missing>','(a)\\2','\\01','\\a','\\_','\\-','\\p{script=Han}',
 '\\p{Script_Extensions=Han}+','\\p{Extended_Pictographic}+','\\p{RGI_Emoji}',
 '(?:a|ab)+','(a)?b\\1','(?<letter>.)\\k<letter>','(?<!b)a','(?=a)a','(?i:a)','(?s:.)',
 '(?<a>a)(?<a>b)','(?<a>a)|(?<a>b)','[\\s\\S]+','a.*b','\\b[a-z]+\\b');
const values=['','a','b','ab','abc','aa','abab','AB','CD','-',')','8','42','123',' ','é','e\u0301','中','中文','가','あ','🙂','🙂🙂','😃','a🙂','aab','abb','aba','A','B','👩‍💻','🇨🇳','❤️','1️⃣','\t','\u00a0','a\u2028b','\u2029'];
async function main(){
 const pairs=rules.flatMap(rule=>values.map(value=>[rule,value]));
 const browser=await chromium.launch({channel:'chrome'});
 let expected;
 try{
  const page=await browser.newPage();
  expected=await page.evaluate(cases=>{
   const input=document.createElement('input');
   document.body.append(input);
   return cases.map(([rule,value])=>{
    input.pattern=rule;
    input.value=value;
    return input.validity.patternMismatch;
   });
  },pairs);
 }finally{await browser.close()}
 const rust=execFileSync('cargo',['run','--quiet','--locked','--manifest-path','verify/pattern/Cargo.toml','--target-dir','.local/pattern-cargo'],{
  cwd:path.resolve(__dirname,'..'),input:pairs.flat().join('\0'),encoding:'utf8',timeout:60000
 }).trim().split(/\r?\n/).map(line=>JSON.parse(line));
 for(const [name,results] of [['Node',pairs.map(([p,v])=>patternMismatch(p,v))],['Rust',rust]]){
  assert.equal(results.length,expected.length);
  const failures=pairs.filter((_,i)=>results[i]!==expected[i]);
  console.log(name,pairs.length,'cases',failures.length,'differences');
  for(const rule of new Set(failures.map(pair=>pair[0])))console.log(JSON.stringify([rule,failures.find(pair=>pair[0]===rule)[1]]));
  if(failures.length)process.exitCode=1;
 }
}
main().catch(error=>{console.error(error);process.exitCode=1});
