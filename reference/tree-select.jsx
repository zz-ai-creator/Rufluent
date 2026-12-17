import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,FlatTree,FlatTreeItem,TreeItemLayout,TreeItemPersonaLayout,Avatar,useHeadlessFlatTree_unstable} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
const nodes=[{value:'Studio'},{value:'Files',parentValue:'Studio'},{value:'Notes',parentValue:'Files'},
 {value:'Design',parentValue:'Studio'},{value:'Mia Chen'},{value:'Export'}];
function Demo({dark,rtl,small,single,trace,model=nodes}){
 const tree=useHeadlessFlatTree_unstable(model,{onCheckedChange:trace?(_,d)=>window.changes.push(d.value+(d.checked?'+':'-')):undefined,selectionMode:single?'single':'multiselect'});
 return <FluentProvider theme={dark?webDarkTheme:webLightTheme} dir={rtl?'rtl':'ltr'} style={{height:300}}>
 <FlatTree {...tree.getTreeProps()} aria-label="Project" size={small?'small':'medium'}
 style={{position:'absolute',left:20,top:20,width:340}}>
 {Array.from(tree.items(),item=><FlatTreeItem key={item.value} {...item.getTreeItemProps()} data-name={item.value}>
 {item.value==='Mia Chen'?<TreeItemPersonaLayout media={<Avatar name={item.value}/>} description="Designer">{item.value}</TreeItemPersonaLayout>:
 <TreeItemLayout>{item.value}</TreeItemLayout>}
 </FlatTreeItem>)}
 </FlatTree></FluentProvider>
}
window.changes=[];
window.show=o=>root.render(<Demo {...o}/>);
