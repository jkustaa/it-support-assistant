const results = [
  {
    "expected": "KB-001",
    "query": "Printteri jättää työt jonoon eikä paperi liiku",
    "keyword": [
      "KB-001",
      0.57
    ],
    "vector": [
      "KB-001",
      2320.037
    ],
    "hybrid": [
      "KB-001",
      0.398
    ]
  },
  {
    "expected": "KB-002",
    "query": "Telakan toinen monitori sanoo no signal",
    "keyword": [
      "KB-002",
      0.239
    ],
    "vector": [
      "-",
      1853.814
    ],
    "hybrid": [
      "KB-002",
      0.324
    ]
  },
  {
    "expected": "KB-003",
    "query": "Teams-palaverissa mun puhe ei kuulu muille",
    "keyword": [
      "KB-003",
      0.222
    ],
    "vector": [
      "-",
      1929.005
    ],
    "hybrid": [
      "KB-003",
      0.261
    ]
  },
  {
    "expected": "KB-004",
    "query": "Toimiston wifi putoilee vähän väliä",
    "keyword": [
      "KB-004",
      0.213
    ],
    "vector": [
      "-",
      1898.113
    ],
    "hybrid": [
      "KB-004",
      0.258
    ]
  },
  {
    "expected": "KB-005",
    "query": "Etätöissä vpn katkee kesken päivän",
    "keyword": [
      "KB-005",
      0.214
    ],
    "vector": [
      "KB-005",
      1888.769
    ],
    "hybrid": [
      "KB-005",
      0.254
    ]
  },
  {
    "expected": "KB-006",
    "query": "Outlok näyttää pelkästään eiliset mailit",
    "keyword": [
      "KB-006",
      0.213
    ],
    "vector": [
      "-",
      1907.735
    ],
    "hybrid": [
      "KB-006",
      0.259
    ]
  },
  {
    "expected": "KB-007",
    "query": "Webkamera antaa mustaa videota",
    "keyword": [
      "KB-007",
      0.198
    ],
    "vector": [
      "KB-007",
      1846.541
    ],
    "hybrid": [
      "KB-007",
      0.239
    ]
  },
  {
    "expected": "KB-008",
    "query": "Kuulokeista kuuluu pelkkää hiljaisuutta",
    "keyword": [
      "-",
      0.219
    ],
    "vector": [
      "-",
      1939.002
    ],
    "hybrid": [
      "-",
      1998.842
    ]
  },
  {
    "expected": "KB-009",
    "query": "Läppäri jumittaa jokaisen ohjelman avauksessa",
    "keyword": [
      "KB-009",
      0.219
    ],
    "vector": [
      "-",
      2602.436
    ],
    "hybrid": [
      "KB-009",
      0.44
    ]
  },
  {
    "expected": "KB-010",
    "query": "C-asemalla on vapaana nolla tavua",
    "keyword": [
      "KB-010",
      0.203
    ],
    "vector": [
      "-",
      2144.33
    ],
    "hybrid": [
      "KB-010",
      0.361
    ]
  },
  {
    "expected": "KB-011",
    "query": "Salasana ei enää kelpaa työkoneelle",
    "keyword": [
      "-",
      0.185
    ],
    "vector": [
      "-",
      1772.256
    ],
    "hybrid": [
      "-",
      1756.15
    ]
  },
  {
    "expected": "KB-012",
    "query": "Vaihdoin puhelinta ja Authenticator jäi vanhaan luuriin",
    "keyword": [
      "KB-012",
      0.227
    ],
    "vector": [
      "-",
      3497.696
    ],
    "hybrid": [
      "KB-012",
      0.474
    ]
  },
  {
    "expected": "KB-013",
    "query": "Sain pankin nimissä oudon kalasteluviestin",
    "keyword": [
      "KB-013",
      0.216
    ],
    "vector": [
      "-",
      1975.143
    ],
    "hybrid": [
      "KB-013",
      0.384
    ]
  },
  {
    "expected": "KB-014",
    "query": "En saa avattua porukan yhteistä verkkokansiota",
    "keyword": [
      "-",
      0.229
    ],
    "vector": [
      "-",
      2021.391
    ],
    "hybrid": [
      "-",
      1935.192
    ]
  },
  {
    "expected": "KB-015",
    "query": "OneDrive näyttää punaista ruksia tiedostojen vieressä",
    "keyword": [
      "KB-015",
      0.225
    ],
    "vector": [
      "-",
      2011.035
    ],
    "hybrid": [
      "KB-015",
      0.35
    ]
  },
  {
    "expected": "KB-016",
    "query": "Selaimessa sivusto jää vain lataamaan",
    "keyword": [
      "KB-016",
      0.207
    ],
    "vector": [
      "-",
      1948.425
    ],
    "hybrid": [
      "KB-016",
      0.27
    ]
  },
  {
    "expected": "KB-017",
    "query": "Hiiren kursori pysyy keskellä ruutua",
    "keyword": [
      "KB-017",
      0.21
    ],
    "vector": [
      "-",
      1907.684
    ],
    "hybrid": [
      "KB-017",
      0.289
    ]
  },
  {
    "expected": "KB-018",
    "query": "Näppäimistön ä muuttui heittomerkiksi",
    "keyword": [
      "KB-018",
      0.21
    ],
    "vector": [
      "-",
      1962.641
    ],
    "hybrid": [
      "KB-018",
      0.3
    ]
  },
  {
    "expected": "KB-019",
    "query": "Teamsin liittymislinkistä ei pääse kokoukseen",
    "keyword": [
      "KB-019",
      0.223
    ],
    "vector": [
      "KB-019",
      1936.839
    ],
    "hybrid": [
      "KB-019",
      0.276
    ]
  },
  {
    "expected": "KB-020",
    "query": "Word pyytää aktivoimaan Officen joka aamu",
    "keyword": [
      "KB-020",
      0.204
    ],
    "vector": [
      "-",
      1912.529
    ],
    "hybrid": [
      "KB-020",
      0.261
    ]
  },
  {
    "expected": "KB-021",
    "query": "Windows-päivitys jämähti ysikymppiin",
    "keyword": [
      "KB-021",
      0.202
    ],
    "vector": [
      "KB-021",
      1909.997
    ],
    "hybrid": [
      "KB-021",
      0.248
    ]
  },
  {
    "expected": "KB-022",
    "query": "Entra ilmoittaa että pääsy on estetty",
    "keyword": [
      "KB-022",
      0.202
    ],
    "vector": [
      "-",
      1872.756
    ],
    "hybrid": [
      "KB-022",
      0.27
    ]
  },
  {
    "expected": "KB-023",
    "query": "Intune väittää ettei työkone täytä vaatimuksia",
    "keyword": [
      "KB-023",
      0.213
    ],
    "vector": [
      "KB-023",
      1965.297
    ],
    "hybrid": [
      "KB-023",
      0.315
    ]
  },
  {
    "expected": "KB-024",
    "query": "SharePointin projektisivu herjaa oikeuksista",
    "keyword": [
      "KB-024",
      0.198
    ],
    "vector": [
      "KB-024",
      1906.243
    ],
    "hybrid": [
      "KB-024",
      0.247
    ]
  },
  {
    "expected": "KB-001",
    "query": "Tulostimeni ei suostu ottamaan töitä vastaan",
    "keyword": [
      "KB-001",
      0.211
    ],
    "vector": [
      "-",
      1934.275
    ],
    "hybrid": [
      "KB-001",
      0.265
    ]
  },
  {
    "expected": "KB-003",
    "query": "Mikki pysyy mykkänä neukkarissa",
    "keyword": [
      "KB-003",
      0.193
    ],
    "vector": [
      "-",
      1874.549
    ],
    "hybrid": [
      "KB-003",
      0.243
    ]
  },
  {
    "expected": "KB-005",
    "query": "Vpn-yhteyteni tippuu kun vaihdan paikkaa",
    "keyword": [
      "KB-005",
      0.196
    ],
    "vector": [
      "KB-005",
      1985.917
    ],
    "hybrid": [
      "KB-005",
      0.246
    ]
  },
  {
    "expected": "KB-012",
    "query": "Kirjautumisen vahvistuspyyntö ei tule kännykkään",
    "keyword": [
      "KB-012",
      0.209
    ],
    "vector": [
      "-",
      2041.212
    ],
    "hybrid": [
      "KB-012",
      0.263
    ]
  },
  {
    "expected": "?",
    "query": "Ääni hävisi äsken",
    "keyword": [
      "?",
      0.191
    ],
    "vector": [
      "?",
      0.191
    ],
    "hybrid": [
      "?",
      0.376
    ]
  },
  {
    "expected": "?",
    "query": "En saa kuvaa ollenkaan",
    "keyword": [
      "?",
      0.192
    ],
    "vector": [
      "?",
      0.129
    ],
    "hybrid": [
      "?",
      0.312
    ]
  },
  {
    "expected": "?",
    "query": "Yhteys temppuilee taas",
    "keyword": [
      "?",
      0.185
    ],
    "vector": [
      "?",
      0.118
    ],
    "hybrid": [
      "?",
      0.242
    ]
  },
  {
    "expected": "?",
    "query": "En osaa sanoa miksi netti pätkii",
    "keyword": [
      "?",
      0.217
    ],
    "vector": [
      "?",
      0.121
    ],
    "hybrid": [
      "?",
      0.264
    ]
  },
  {
    "expected": "-",
    "query": "Tarvitsen kulkukortin uudelle työntekijälle",
    "keyword": [
      "-",
      0.202
    ],
    "vector": [
      "-",
      2079.171
    ],
    "hybrid": [
      "-",
      1948.852
    ]
  },
  {
    "expected": "-",
    "query": "Mistä saan uuden työtuolin",
    "keyword": [
      "-",
      0.215
    ],
    "vector": [
      "-",
      1950.982
    ],
    "hybrid": [
      "-",
      1847.849
    ]
  },
  {
    "expected": "-",
    "query": "Voitteko hyväksyä matkalaskuni",
    "keyword": [
      "-",
      0.207
    ],
    "vector": [
      "-",
      1885.133
    ],
    "hybrid": [
      "-",
      1868.616
    ]
  },
  {
    "expected": "-",
    "query": "Kopioikaa poistettu tietokanta varmistuksesta",
    "keyword": [
      "-",
      0.188
    ],
    "vector": [
      "-",
      1975.283
    ],
    "hybrid": [
      "-",
      1956.581
    ]
  },
  {
    "expected": "-",
    "query": "Haluaisin tilata uuden puhelimen",
    "keyword": [
      "-",
      0.185
    ],
    "vector": [
      "-",
      1878.102
    ],
    "hybrid": [
      "-",
      1861.118
    ]
  },
  {
    "expected": "-",
    "query": "Kuka voi avata laskutuskauden",
    "keyword": [
      "-",
      0.186
    ],
    "vector": [
      "-",
      1841.317
    ],
    "hybrid": [
      "-",
      1845.235
    ]
  },
  {
    "expected": "-",
    "query": "Saako varaston oven lukon vaihdettua",
    "keyword": [
      "-",
      0.189
    ],
    "vector": [
      "-",
      1838.333
    ],
    "hybrid": [
      "-",
      1850.344
    ]
  },
  {
    "expected": "-",
    "query": "Miten teen nimenvaihdoksen palkkahallintoon",
    "keyword": [
      "-",
      0.189
    ],
    "vector": [
      "-",
      1905.91
    ],
    "hybrid": [
      "-",
      1894.886
    ]
  }
];
