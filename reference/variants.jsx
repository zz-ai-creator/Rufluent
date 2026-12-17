import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,Button,Body1,tokens} from '@fluentui/react-components';
import variants from '../tokens/variants.json';
function Card(){
 return <div style={{width:248,height:122,margin:20,flexShrink:0,boxShadow:tokens.shadow4,borderRadius:tokens.borderRadiusMedium,position:'relative'}}>
 <Body1 style={{position:'absolute',left:16,top:18,width:210}}>Project settings</Body1>
 <div style={{position:'absolute',left:16,top:62,display:'flex',gap:tokens.spacingHorizontalM}}>
 <Button appearance="primary" style={{height:36}}>Apply</Button><Button style={{height:36}}>Cancel</Button>
 </div></div>
}
const style={display:'flex',height:164};
createRoot(document.querySelector('#root')).render(<FluentProvider theme={webLightTheme} style={style}><Card/>
 <FluentProvider theme={variants.studio.tokens} style={style}><Card/>
  <FluentProvider theme={variants.studioOcean.tokens} style={style}><Card/></FluentProvider>
 </FluentProvider>
</FluentProvider>);
