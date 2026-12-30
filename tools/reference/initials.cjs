// Run from tools/reference after building the local library's initials probe.
const {getInitials}=require('./node_modules/@fluentui/react-avatar/lib-commonjs/utils/getInitials.cjs')
const assert=require('node:assert/strict')
const {spawnSync}=require('node:child_process')
const names=['','Chen','Ada Lovelace','Mary Jane Smith','a b c d','A. Lee','+1 555-1234 ext 5',
  '1x4','42','7','Álvaro García','李明','𠀀华 Lee','نور','山田 太郎','한글','Anne-Marie P.',
  'Kim [contractor','A\tB','A  B','Straße Meyer','ß Meier','Leo (guest) Tan','Éva']
const cases=[]
for(const name of names) for(const suffix of ['',' Lee',' {external}',' (unknown','  Jr. PhD'])
  for(const rtl of [false,true]) for(const firstInitialOnly of [false,true])
    cases.push([name+suffix,rtl,firstInitialOnly,getInitials(name+suffix,rtl,{firstInitialOnly})])
const input=cases.map(([name,rtl,first])=>Number(rtl)+''+Number(first)+name+'\n').join('')
const result=spawnSync(process.argv[2],[],{input,encoding:'utf8'})
assert.equal(result.status,0,result.stderr)
const actual=result.stdout.replaceAll('\r\n','\n').split('\n')
assert.equal(actual.length,cases.length+1)
for(const [i,row] of cases.entries()) assert.equal(actual[i],row[3],JSON.stringify(row))
console.log(cases.length+' initials cases match')
