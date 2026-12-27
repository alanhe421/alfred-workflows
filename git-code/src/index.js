/**
 * usage
 * /usr/local/bin/node ./index.js {query}
 */
const { utils, http } = require('@stacker/alfred-utils');
const { Workflow } = require('@stacker/alfred-utils/dist/workflow');
const [, , query] = process.argv;
const wf = new Workflow();
const cnbIcon = 'icon/cnb.png';
(async function () {
  const sources = Object.keys(process.env)
    .filter(key => /^base_url_[1-9]\d*$/.test(key))
    .map(key => Number(key.slice('base_url_'.length)))
    .filter(index => process.env[`base_url_${index}`] && process.env[`access_token_${index}`])
    .sort((a, b) => a - b);

  if (!sources.length) {
    utils.printScriptFilter({ items: [utils.buildItem({
      title: 'Token or URL missing',
      subtitle: 'Configure base_url_N and access_token_N with the same number'
    })] });
    return;
  }
  await Promise.all(sources.map(index => searchProjects(
    process.env[`access_token_${index}`], process.env[`base_url_${index}`].trim(),
    process.env[`score_${index}`], index
  )));
  wf.run();
})();

async function searchProjects(token, baseUrl, score, index) {
  let label = `Source ${index}`;
  let isCnb = false;
  try {
    const url = new URL(baseUrl);
    isCnb = url.hostname === 'cnb.cool';
    if (!['https:', 'http:'].includes(url.protocol) || url.username || url.password ||
        url.search || url.hash) throw new Error('Invalid service URL');
    label = url.host;
    if (isCnb) {
      if (url.origin !== 'https://cnb.cool' || url.pathname !== '/') {
        throw new Error('Invalid CNB URL');
      }
      await searchCnb(token, score);
      return;
    }
    const instance = http.createHttpClient(baseUrl);
    const res = await instance.get('/api/v3/projects', {
      timeout: 5000,
      maxRedirects: 0,
      params: {
        private_token: token,
        page: 1,
        per_page: process.env.per_page || 20,
        sort: 'desc',
        order_by: 'last_activity_at',
        search: query?.trim()
      }
    });
    res.data.forEach((item) => {
      wf.addWorkflowItem({
        item: {
          uid: item.ssh_url_to_repo + item.name_with_namespace,
          title: item.name_with_namespace,
          subtitle:
            (item.archived ? '🔒Archived project , ' : '') + item.description,
          arg: item.web_url,
          autocomplete: item.name_with_namespace,
          icon: {
            path: `icon/icon-theme${(index % 4) + 1}.png`
          },
          mods: {
            cmd: {
              arg: item.ssh_url_to_repo,
              subtitle: `⏎ to Copy SSH URL:${item.ssh_url_to_repo}`
            },
            alt: {
              variables: {
                projectId: item.id,
                projectName: item.name_with_namespace,
                projectPath: item.path_with_namespace,
                token,
                baseUrl
              }
            }
          },
          variables: {
          }
        },
        score
      });
    });
    wf.addWorkflowItem({
      item: utils.buildItem({
        title: `Search for '${query}'`,
        subtitle: `Goto ${baseUrl}`,
        arg: `${baseUrl}/primarySearch?search=${query}`,
        icon: {
          path: `icon/icon-theme${(index % 3) + 1}.png`
        }
      }),
      score
    });
  } catch (e) {
    const details = isCnb && e.response?.status === 403 ? cnbForbiddenDetails(e.response.data) : {};
    wf.addWorkflowItem({
      item: utils.buildItem({
        icon: {
          path: isCnb ? cnbIcon : 'icon/icon-error.png'
        },
        title: label,
        valid: false,
        subtitle: e.response ? `Search failed (HTTP ${e.response.status})` : 'Check the service URL and connection',
        ...details
      }),
      score: details.valid ? -Infinity : score
    });
  }
}

function cnbForbiddenDetails(data) {
  const message = data?.errmsg;
  if (typeof message !== 'string' || message.length > 1024) return {};
  if (/^IP (?:address )?not allowed\.?$/i.test(message)) {
    return { subtitle: '访问被拒绝（403），当前 IP 不在允许范围内' };
  }
  if (data.errcode !== 10023 && data.errcode !== '10023') return {};
  const match = /(?:^|[.]\s+)Missing required scopes:\s*([^\r\n]+?)\.?$/i.exec(message);
  if (!match) return {};

  const scopes = [...new Set(match[1].trim().split(/[,\s]+/))];
  if (!scopes.every(scope => /^[a-z][a-z0-9-]{0,63}:(?:r|rw|w)$/.test(scope))) return {};
  const list = scopes.join('、');
  const summary = scopes.length > 2 || (scopes.length > 1 && list.length > 24)
    ? `${scopes[0]} 等 ${scopes.length} 项` : `${list} `;
  const explanation = `权限不足（403），缺少 ${list}`;
  return {
    subtitle: `缺少 ${summary}权限 · 回车打开令牌设置`,
    text: { largetype: explanation, copy: explanation },
    valid: true,
    arg: 'https://cnb.cool/profile/token',
    mods: { cmd: { valid: false }, alt: { valid: false }, ctrl: { valid: false } }
  };
}

async function searchCnb(token, score) {
  const client = http.createHttpClient('https://api.cnb.cool');
  const { data } = await client.get('/user/repos', {
    headers: { Authorization: `Bearer ${token}` },
    params: { search: query?.trim() || '', role: 'Guest', page: 1, page_size: process.env.per_page || 20 },
    timeout: 5000,
    maxRedirects: 0
  });
  for (const repo of data) {
    const url = new URL(repo.web_url);
    if (url.origin !== 'https://cnb.cool' || url.username || url.password) continue;
    wf.addWorkflowItem({
      score,
      item: {
        uid: `cnb:${repo.path}`,
        title: repo.path,
        subtitle: ['CNB', repo.description].filter(Boolean).join(' · '),
        autocomplete: repo.path,
        arg: url.href,
        icon: { path: cnbIcon },
        mods: {
          cmd: { valid: false, subtitle: 'Use Ctrl to copy the HTTPS clone URL' },
          alt: { valid: false, subtitle: 'Press Return to open the CNB repository' }
        }
      }
    });
  }
}
