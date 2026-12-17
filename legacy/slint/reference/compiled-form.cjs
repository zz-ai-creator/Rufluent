const path=require('node:path'),assert=require('node:assert/strict');
module.exports=function compiled(binary,cases){
 const exe=path.resolve(__dirname,'../.local/text-cargo/debug/'+binary+'.exe');
 const inputs=cases.map(({trace,...config})=>config);
 const run=require('node:child_process').spawnSync(exe,[],{
  windowsHide:true,encoding:'utf8',timeout:60000,input:JSON.stringify(inputs)
 });
 assert.equal(run.status,0,run.error?.message??run.stderr);
 const rows=JSON.parse(run.stdout);
 assert.equal(rows.length,cases.length);
 for(const [i,c] of cases.entries()){
  assert.equal(rows[i].length,c.trace.length);
  for(const [j,expected] of c.trace.entries())assert.deepEqual(rows[i][j],expected,'Compiled case '+i+', step '+j);
 }
 console.log(rows.flat().length,'compiled snapshots matched');
}
