import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,FlatTree,FlatTreeItem,TreeItemLayout,TreeItemPersonaLayout,Avatar} from '@fluentui/react-components';
import {Folder20Regular,Document20Regular} from '@fluentui/react-icons';
const root=createRoot(document.getElementById('root'));
const nodes=[
 ['Studio',1,null,true,1,3],['Files',2,'Studio',true,1,2],['Notes',3,'Files',false,1,1],
 ['Design',2,'Studio',false,2,2],['Mia Chen',1,null,false,2,3],['Export',1,null,false,3,3]
];
function Demo({dark,rtl,small,appearance,search,labels}){
 const [open,setOpen]=React.useState([]);
 return <FluentProvider theme={dark?webDarkTheme:webLightTheme} dir={rtl?'rtl':'ltr'} style={{height:300}}>
 <FlatTree aria-label="Project" size={small?'small':'medium'} appearance={appearance}
 style={{position:'absolute',left:20,top:20,width:340}} openItems={open}
 onOpenChange={(_,d)=>setOpen([...d.openItems])}>
 {nodes.filter(([,level,parent])=>level===1||(open.includes('Studio')&&open.includes(parent))).map(([label,level,parent,branch,pos,total])=>
 <FlatTreeItem key={label} value={label} itemType={branch?'branch':'leaf'} parentValue={parent??undefined}
 aria-level={level} aria-posinset={pos} aria-setsize={total} data-name={label}>
 {label==='Mia Chen'?<TreeItemPersonaLayout media={<Avatar name={label}/>} description="Designer">{label}</TreeItemPersonaLayout>:
 <TreeItemLayout iconBefore={branch?<Folder20Regular/>:label==='Notes'?<Document20Regular/>:undefined}
 aside={label==='Design'?'v2':undefined}>{labels?.[label]??(search?({Files:'Sketch',Notes:'Scene',Design:'1 Design',Export:'_Export'}[label]??label):label)}</TreeItemLayout>}
 </FlatTreeItem>)}
 </FlatTree></FluentProvider>
}
window.show=o=>root.render(<Demo {...o}/>);
