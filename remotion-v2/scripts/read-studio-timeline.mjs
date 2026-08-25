import fs from 'node:fs';
import {parse} from '@babel/parser';
import traverseModule from '@babel/traverse';

const traverse = traverseModule.default ?? traverseModule;
const filename = process.argv[2];
if (!filename) throw new Error('Missing CurrentProject.tsx path');
const source = fs.readFileSync(filename, 'utf8');
const projectId = source.match(/export const CURRENT_PROJECT_ID = "([a-f0-9]+)"/)?.[1] ?? null;
const ast = parse(source, {sourceType: 'module', plugins: ['jsx', 'typescript']});

const propertyName = (node) => {
  if (node.type === 'Identifier') return node.name;
  if (node.type === 'StringLiteral') return node.value;
  return null;
};

const evaluate = (node) => {
  if (!node) return true;
  if (node.type === 'JSXExpressionContainer') return evaluate(node.expression);
  if (node.type === 'StringLiteral' || node.type === 'NumericLiteral' || node.type === 'BooleanLiteral') return node.value;
  if (node.type === 'NullLiteral') return null;
  if (node.type === 'UnaryExpression' && node.operator === '-') return -Number(evaluate(node.argument));
  if (node.type === 'TemplateLiteral' && node.expressions.length === 0) return node.quasis[0].value.cooked ?? '';
  if (node.type === 'ArrayExpression') return node.elements.map(evaluate);
  if (node.type === 'ObjectExpression') {
    const out = {};
    for (const prop of node.properties) {
      if (prop.type !== 'ObjectProperty') continue;
      const key = propertyName(prop.key);
      if (key !== null) out[key] = evaluate(prop.value);
    }
    return out;
  }
  if (node.type === 'CallExpression' && node.callee.type === 'Identifier' && node.callee.name === 'staticFile') {
    return evaluate(node.arguments[0]);
  }
  return undefined;
};

const components = [];
traverse(ast, {
  JSXOpeningElement(path) {
    if (path.node.name.type !== 'JSXIdentifier') return;
    const component = path.node.name.name;
    if (!['SceneItem', 'MediaItem', 'TextItem', 'AudioItem'].includes(component)) return;
    const props = {};
    for (const attr of path.node.attributes) {
      if (attr.type !== 'JSXAttribute' || attr.name.type !== 'JSXIdentifier') continue;
      props[attr.name.name] = evaluate(attr.value);
    }
    components.push({component, props});
  },
});

process.stdout.write(JSON.stringify({projectId, components}));
