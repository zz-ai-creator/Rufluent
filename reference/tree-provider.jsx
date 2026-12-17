import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,Tree,TreeItem,TreeRootReset,TreeItemLayout} from '@fluentui/react-components';
import variants from '../tokens/variants.json';
const root=createRoot(document.getElementById('root'));
const themes=[webLightTheme,webDarkTheme,{...webLightTheme,...variants.studio.tokens}];
const leaf=(value,label)=><TreeItem itemType="leaf" value={value}><TreeItemLayout>{label}</TreeItemLayout></TreeItem>;
window.show=({id,scheme,rtl,small,marked})=>root.render(
 <FluentProvider key={id} theme={themes[scheme===7?2:scheme]} dir={rtl?'rtl':'ltr'} style={{height:200}}>
 <Tree aria-label="Files" size={small?'small':'medium'} selectionMode="multiselect"
 checkedItems={marked?['folder','branch','leaf','end']:[]} openItems={['folder','branch']}
 style={{position:'absolute',left:20,top:20,width:320}}>
 <TreeItem itemType="branch" value="folder"><TreeItemLayout>Folder</TreeItemLayout>
 <Tree><TreeItem itemType="branch" value="branch"><TreeItemLayout>Branch</TreeItemLayout>
 <Tree>{leaf('leaf','Document')}
 <TreeRootReset><Tree aria-label="Separate" selectionMode="single">{leaf('file','Independent')}</Tree></TreeRootReset>
 </Tree></TreeItem></Tree></TreeItem>
 {leaf('end','Sibling')}</Tree></FluentProvider>);
