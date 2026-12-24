/**
 * @fileoverview Style rules that Prettier does not cover, after the Google
 * JavaScript Style Guide.
 */

import jsdoc from 'eslint-plugin-jsdoc';

const DOCUMENTED = {
  ArrowFunctionExpression: false,
  ClassDeclaration: true,
  FunctionDeclaration: true,
  MethodDefinition: true,
};

export default [
  jsdoc.configs['flat/recommended-typescript-flavor-error'],
  {
    rules: {
      'camelcase': ['error', {properties: 'never'}],
      'curly': ['error', 'multi-line'],
      'eqeqeq': 'error',
      'no-unused-vars': 'error',
      'no-var': 'error',
      'prefer-const': 'error',
      // Every function has a description, typed arguments and a typed return.
      'jsdoc/require-jsdoc': [
        'error',
        {
          contexts: ['Property > FunctionExpression'],
          require: DOCUMENTED,
        },
      ],
      'jsdoc/require-description': [
        'error',
        {contexts: Object.keys(DOCUMENTED).slice(1)},
      ],
      'jsdoc/require-returns': [
        'error',
        {forceRequireReturn: true, checkGetters: true},
      ],
      // `tsc` checks the types, with better knowledge of them.
      'jsdoc/no-undefined-types': 'off',
      'jsdoc/reject-any-type': 'off',
      'jsdoc/tag-lines': 'off',
    },
    settings: {
      jsdoc: {tagNamePreference: {file: 'fileoverview', returns: 'return'}},
    },
  },
];
