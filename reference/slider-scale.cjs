const path=require('node:path');
const percent=Number(process.env.VM_SLIDER_PERCENT||100);
if(![100,125,150,175,200].includes(percent))throw Error('Unsupported slider scale');
module.exports={scale:percent/100,dir:path.resolve(__dirname,'../.local/slider'+(percent===100?'':'-'+percent))};
