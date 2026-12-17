import React from 'react';
import { createRoot } from 'react-dom/client';
import { FluentProvider, webLightTheme, Persona, Link, Badge } from '@fluentui/react-components';
const root = createRoot(document.getElementById('root'));
const sizes = ['extra-small','small','medium','large','extra-large','huge'];
const slot = (width,height,children) => ({style:{width,height},children});
window.show = (items) => root.render(<>{items.map(({reverse,compact,rows,ordinal,pos},i)=>
  <FluentProvider key={i} theme={webLightTheme} dir={reverse?'rtl':'ltr'}>
    <Persona name="Ada Lovelace" size={sizes[ordinal]} presence={{status:'available'}} presenceOnly={compact}
      textPosition={['after','before','below'][pos%3]} textAlignment={pos>=3?'center':'start'}
      style={{width:272}} primaryText={slot(112,24,<Link>Ada Lovelace</Link>)}
      secondaryText={(rows&1)?slot(84,22,<Badge>Design</Badge>):undefined}
      tertiaryText={(rows&2)?slot(94,18,'London'):undefined}
      quaternaryText={(rows&4)?slot(104,26,<Link>Contact</Link>):undefined}/>
  </FluentProvider>)}</>);
