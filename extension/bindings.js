// Demo bindings shared by the team: which real post stands for which seeded post.
// Key: what the popup shows as "This post" on the post's own page. Value: a post id from
// data/noted-posts.js. Bindings made in the popup are kept in the browser and win over these.
//
// Only posts published by our own demo accounts, with the invented text from seed/content.py.
// Never bind a real person's post.
globalThis.CONCORDE_BINDINGS = {
  'instagram:DgfCcpePsPU': 'p17', // https://www.instagram.com/concorde_user/p/DgfCcpePsPU/
  // Facebook, profile "Adoptai Concorde" (our demo account), published 3 December 2026, audience: friends.
  // One post has two addresses: its own (pfbid…) and, with a photo, the photo's (fbid).
  'facebook:pfbid032MREUdDJmQySd8Xhd5d6b2nZAR8eVi8M9bxmmgqHojmwMB6k4xYFPKWNvfcUgrkGl': 'p17',
  'facebook:122097698301572902': 'p17', // the photo of the p17 post
  'facebook:pfbid02YqrmheY1Hdq5QKAraUFRUGhYr7SHP81Vtde5Xe5DjAMjt1p3VoTzbXC8XMCPKd6Fl': 'p29',
  'facebook:pfbid024cFeYeHUPJUx7ef6LKnRkcAqakp4TCdGfENtEzXiBWYCdiW9scJnb48bY1arF4ePl': 'p12',
  // Demo video post "Too much pain au chocolat causes cancer." (3 December 2026). Instagram: private
  // profile; Facebook: audience friends. p90 is added by hand in data/noted-posts.js.
  'instagram:DgfWXD8vVfwHSvvCm3rWX5zFHDof6X5wI_KpH80': 'p90', // the address a private profile gives
  'instagram:DgfWXD8vVfw': 'p90',
  'facebook:pfbid02g6ePeXXeJDRfp2QSCXpi9KkApCuxSj6GxVuz4jPwnQXDRLc8Ezarfp41qyTzMYiyl': 'p90',
  // Published 3 December 2026, evening, from extension/demo-posts/ (scripts/export_demo_posts.py).
  // Instagram, private profile concorde_user: the address a private profile gives, and its short form.
  // A post without a note in data/noted-posts.js (p46 has only a hidden one) shows no panel.
  'instagram:DgfnfS7jZ9c0-jm4O9fZnrH6Wmj4IsT6C8xx6Y0': 'p04',
  'instagram:DgfnfS7jZ9c': 'p04',
  'instagram:DgfnhglDeycsEO_l-9AmGlIuPVs2JvLu1sYjm80': 'p06',
  'instagram:DgfnhglDeyc': 'p06',
  // p09 is published as instagram:DgfnjuWDaE2 and left out on purpose: it is the demo's post WITHOUT a note.
  // The app reads the text on the screen and finds the note of the same claim elsewhere (story p09).
  'instagram:DgfnazPjdBveIHBaqo6tH4fjuhN9hwk1BcHNJk0': 'p12',
  'instagram:DgfnazPjdBv': 'p12',
  'instagram:DgfnpYgjei6Eqd0wQZcBfCyDhLLqL_e0NX_RgQ0': 'p18',
  'instagram:DgfnpYgjei6': 'p18',
  'instagram:DgfnrmTjVGZy6nwzpXPDh5JAOfZmiDlmVfeg940': 'p19',
  'instagram:DgfnrmTjVGZ': 'p19',
  'instagram:Dgfntz7jZz8lVl3mkM29JWmyddJSsqQzD_MtUE0': 'p20',
  'instagram:Dgfntz7jZz8': 'p20',
  'instagram:DgfnwDPjbEnT-K5811Sc2NUHta_eJJCjsBFT-s0': 'p21',
  'instagram:DgfnwDPjbEn': 'p21',
  'instagram:DgfnySTjZQg1jvFW1E4LnLEp5e2RYXvmcOhS540': 'p22',
  'instagram:DgfnySTjZQg': 'p22',
  'instagram:DgfndDfDUkdeApOtF0FC_4WMEY21Y-4ReZbOgs0': 'p29',
  'instagram:DgfndDfDUkd': 'p29',
  'instagram:Dgfm4JZDW5Bip2LaK2pZrXORtamx-16lADTtbs0': 'p39',
  'instagram:Dgfm4JZDW5B': 'p39',
  'instagram:Dgfm6Z9jYJ6rZZXVahwiDbzgzlaFeVooR_urN40': 'p45',
  'instagram:Dgfm6Z9jYJ6': 'p45',
  'instagram:DgfmuGUDRAvuzVsRvDGkvY_43LmHj2FRHa7lfk0': 'p46',
  'instagram:DgfmuGUDRAv': 'p46',
  'instagram:Dgfm8r-DSQn2VuuRs72fHC7dDLcN0OIO9hjeVs0': 'p47',
  'instagram:Dgfm8r-DSQn': 'p47',
  'instagram:DgfmweljaddfszCBwPqDV2KUZLeKpL3luncltI0': 'p49',
  'instagram:Dgfmweljadd': 'p49',
  'instagram:DgfnFGCP_KxLWh7tOpJd5EEvjl3VdfWlBARDgA0': 'p50',
  'instagram:DgfnFGCP_Kx': 'p50',
  'instagram:DgfnUCfPOw3RNi3CB2pudhKnlpGfoHg_yw1n7Q0': 'p52',
  'instagram:DgfnUCfPOw3': 'p52',
  'instagram:DgfmneEjZWvreA_YlOHePBH3liRJNzn_1wxORs0': 'p53',
  'instagram:DgfmneEjZWv': 'p53',
  'instagram:Dgfmr6sjfiPWOMkjYryVyor1GIYnwlAhJEy6fE0': 'p55',
  'instagram:Dgfmr6sjfiP': 'p55',
  'instagram:Dgfm15ojTGVSHSR3_ZU6rUd8nQoeX-H-kjLqvk0': 'p57',
  'instagram:Dgfm15ojTGV': 'p57',
  'instagram:Dgfmd6WPBcKsK26uGMVYv0uoT2dOSmI7Yvo0Bo0': 'p58',
  'instagram:Dgfmd6WPBcK': 'p58',
  'instagram:DgfnNooPGV6PgCmKtZukwKGM7uhR2xaHWfmt4U0': 'p59',
  'instagram:DgfnNooPGV6': 'p59',
  'instagram:Dgfmjg7DdjGnXI9WJvtzhUviBg5OznwcxEmlR80': 'p60',
  'instagram:Dgfmjg7DdjG': 'p60',
  // Facebook, profile "Adoptai Concorde", audience friends. Photo posts are bound by the photo's fbid;
  // their pfbid addresses are not bound yet (bind them from the popup if a post's own page is used).
  'facebook:122097826365572902': 'p10',
  'facebook:122097826515572902': 'p14',
  'facebook:122097827421572902': 'p23',
  'facebook:122097827631572902': 'p24',
  'facebook:122097828153572902': 'p25',
  'facebook:122097828489572902': 'p26',
  'facebook:122097826707572902': 'p30',
  'facebook:122097826977572902': 'p34',
  'facebook:122097827163572902': 'p37',
  'facebook:122097823839572902': 'p40',
  'facebook:122097824181572902': 'p42',
  'facebook:122097824475572902': 'p43',
  'facebook:122097824757572902': 'p44',
  'facebook:122097825129572902': 'p48',
  'facebook:122097825399572902': 'p54',
  'facebook:122097825741572902': 'p56',
  'facebook:2679362895845892': 'p41', // video, /reel/<id>
  'facebook:1510038838854012': 'p51', // video, /reel/<id>; p51 has no note
}
