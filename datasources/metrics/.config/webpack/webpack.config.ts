import CopyWebpackPlugin from 'copy-webpack-plugin';
import ForkTsCheckerWebpackPlugin from 'fork-ts-checker-webpack-plugin';
import path from 'path';
import fs from 'fs';
import { fileURLToPath } from 'url';
import { glob } from 'glob';
import { Configuration, ExternalItemFunctionData } from 'webpack';

// @ts-ignore - no types available
import ReplaceInFileWebpackPlugin from 'replace-in-file-webpack-plugin';

// ESM-compatible __dirname
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const SOURCE_DIR = './src';

function getPackageJson() {
  return JSON.parse(fs.readFileSync(path.resolve(process.cwd(), 'package.json'), 'utf-8'));
}

function getPluginJson() {
  return JSON.parse(fs.readFileSync(path.resolve(process.cwd(), `${SOURCE_DIR}/plugin.json`), 'utf-8'));
}

async function getEntries(): Promise<Record<string, string>> {
  const entries: Record<string, string> = {};
  const modules = await glob('**/module.{ts,tsx,js,jsx}', { cwd: SOURCE_DIR });
  
  modules.forEach((moduleFile) => {
    const entryName = moduleFile.replace(/\/module\.[tj]sx?$/, '').replace(/module\.[tj]sx?$/, 'module');
    entries[entryName || 'module'] = `./${SOURCE_DIR}/${moduleFile}`;
  });
  
  return entries;
}

const config = async (env: Record<string, unknown>): Promise<Configuration> => {
  const pluginJson = getPluginJson();
  const packageJson = getPackageJson();
  const baseDir = path.resolve(__dirname, '../..');
  const isProduction = env.production === 'true' || env.production === true;

  return {
    cache: {
      type: 'filesystem',
      buildDependencies: {
        config: [__filename],
      },
    },
    context: baseDir,
    devtool: isProduction ? 'source-map' : 'eval-source-map',
    entry: await getEntries(),
    externals: [
      'lodash',
      'jquery',
      'moment',
      'slate',
      'emotion',
      '@emotion/react',
      '@emotion/css',
      'prismjs',
      'slate-plain-serializer',
      '@grafana/slate-react',
      'react',
      'react-dom',
      'react-redux',
      'redux',
      'rxjs',
      'react-router',
      'react-router-dom',
      'd3',
      'angular',
      '@grafana/ui',
      '@grafana/runtime',
      '@grafana/data',
      '@grafana/schema',
      // Mark runtime chunk as external
      function (
        { request }: ExternalItemFunctionData,
        callback: (err?: Error | null, result?: string) => void
      ) {
        const prefix = 'runtime/';
        if (request && request.indexOf(prefix) === 0) {
          return callback(null, request);
        }
        callback();
      },
    ],
    mode: isProduction ? 'production' : 'development',
    module: {
      rules: [
        {
          exclude: /(node_modules)/,
          test: /\.[tj]sx?$/,
          use: {
            loader: 'swc-loader',
            options: {
              jsc: {
                baseUrl: path.resolve(baseDir, 'src'),
                target: 'es2018',
                loose: false,
                parser: {
                  syntax: 'typescript',
                  tsx: true,
                  decorators: false,
                  dynamicImport: true,
                },
              },
            },
          },
        },
        {
          test: /\.s?css$/,
          use: ['style-loader', 'css-loader', 'sass-loader'],
        },
        {
          test: /\.(png|jpe?g|gif|svg)$/,
          type: 'asset/resource',
          generator: {
            publicPath: `public/plugins/${pluginJson.id}/img/`,
            outputPath: 'img/',
            filename: isProduction ? '[hash][ext]' : '[name][ext]',
          },
        },
        {
          test: /\.(woff|woff2|eot|ttf|otf)(\?v=\d+\.\d+\.\d+)?$/,
          type: 'asset/resource',
          generator: {
            publicPath: `public/plugins/${pluginJson.id}/fonts/`,
            outputPath: 'fonts/',
            filename: isProduction ? '[hash][ext]' : '[name][ext]',
          },
        },
      ],
    },
    output: {
      clean: {
        keep: /plugin\.json|.*?LICENSE.*/,
      },
      filename: '[name].js',
      library: {
        type: 'amd',
      },
      path: path.resolve(baseDir, 'dist'),
      publicPath: `public/plugins/${pluginJson.id}/`,
      uniqueName: pluginJson.id,
    },
    plugins: [
      new CopyWebpackPlugin({
        patterns: [
          { from: 'README.md', to: '.', force: true, noErrorOnMissing: true },
          { from: 'CHANGELOG.md', to: '.', force: true, noErrorOnMissing: true },
          { from: 'LICENSE', to: '.', force: true, noErrorOnMissing: true },
          { from: '**/*.json', to: '.', context: 'src' },
          { from: '**/*.svg', to: '.', context: 'src', noErrorOnMissing: true },
          { from: '**/*.png', to: '.', context: 'src', noErrorOnMissing: true },
          { from: 'img/**/*', to: '.', context: 'src', noErrorOnMissing: true },
        ],
      }),
      new ForkTsCheckerWebpackPlugin({
        async: !isProduction,
        issue: {
          include: [{ file: '**/*.{ts,tsx}' }],
        },
        typescript: { configFile: path.join(baseDir, 'tsconfig.json') },
      }),
      new ReplaceInFileWebpackPlugin([
        {
          dir: 'dist',
          files: ['plugin.json'],
          rules: [
            {
              search: '%VERSION%',
              replace: packageJson.version,
            },
            {
              search: '%TODAY%',
              replace: new Date().toISOString().substring(0, 10),
            },
          ],
        },
      ]),
    ],
    resolve: {
      extensions: ['.js', '.jsx', '.ts', '.tsx'],
      unsafeCache: true,
    },
  };
};

export default config;
