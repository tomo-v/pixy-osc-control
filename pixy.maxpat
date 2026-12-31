{
 "patcher": {
  "fileversion": 1,
  "rect": [
   100,
   100,
   530,
   310
  ],
  "boxes": [
   {
    "box": {
     "id": "help",
     "maxclass": "comment",
     "text": "pixy-osc-control    \u2022    Set the host below to the Linux VM address",
     "patching_rect": [
      20,
      10,
      480,
      24
     ]
    }
   },
   {
    "box": {
     "id": "udp",
     "maxclass": "newobj",
     "text": "udpsend 127.0.0.1 9000",
     "patching_rect": [
      150,
      250,
      200,
      24
     ]
    }
   },
   {
    "box": {
     "id": "pan0",
     "maxclass": "message",
     "text": "/pixy/pan -5",
     "patching_rect": [
      20,
      45,
      140,
      24
     ]
    }
   },
   {
    "box": {
     "id": "pan1",
     "maxclass": "message",
     "text": "/pixy/pan 0",
     "patching_rect": [
      175,
      45,
      140,
      24
     ]
    }
   },
   {
    "box": {
     "id": "pan2",
     "maxclass": "message",
     "text": "/pixy/pan 5",
     "patching_rect": [
      330,
      45,
      140,
      24
     ]
    }
   },
   {
    "box": {
     "id": "tilt0",
     "maxclass": "message",
     "text": "/pixy/tilt -5",
     "patching_rect": [
      20,
      82,
      140,
      24
     ]
    }
   },
   {
    "box": {
     "id": "tilt1",
     "maxclass": "message",
     "text": "/pixy/tilt 0",
     "patching_rect": [
      175,
      82,
      140,
      24
     ]
    }
   },
   {
    "box": {
     "id": "tilt2",
     "maxclass": "message",
     "text": "/pixy/tilt 5",
     "patching_rect": [
      330,
      82,
      140,
      24
     ]
    }
   },
   {
    "box": {
     "id": "zoom0",
     "maxclass": "message",
     "text": "/pixy/zoom 100",
     "patching_rect": [
      20,
      119,
      140,
      24
     ]
    }
   },
   {
    "box": {
     "id": "zoom1",
     "maxclass": "message",
     "text": "/pixy/zoom 110",
     "patching_rect": [
      175,
      119,
      140,
      24
     ]
    }
   },
   {
    "box": {
     "id": "zoom2",
     "maxclass": "message",
     "text": "/pixy/zoom 120",
     "patching_rect": [
      330,
      119,
      140,
      24
     ]
    }
   },
   {
    "box": {
     "id": "tracking0",
     "maxclass": "message",
     "text": "/pixy/tracking 0",
     "patching_rect": [
      20,
      156,
      140,
      24
     ]
    }
   },
   {
    "box": {
     "id": "tracking1",
     "maxclass": "message",
     "text": "/pixy/tracking 1",
     "patching_rect": [
      175,
      156,
      140,
      24
     ]
    }
   },
   {
    "box": {
     "id": "autofocus0",
     "maxclass": "message",
     "text": "/pixy/autofocus 0",
     "patching_rect": [
      20,
      193,
      140,
      24
     ]
    }
   },
   {
    "box": {
     "id": "autofocus1",
     "maxclass": "message",
     "text": "/pixy/autofocus 1",
     "patching_rect": [
      175,
      193,
      140,
      24
     ]
    }
   }
  ],
  "lines": [
   {
    "patchline": {
     "source": [
      "pan0",
      0
     ],
     "destination": [
      "udp",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "pan1",
      0
     ],
     "destination": [
      "udp",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "pan2",
      0
     ],
     "destination": [
      "udp",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "tilt0",
      0
     ],
     "destination": [
      "udp",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "tilt1",
      0
     ],
     "destination": [
      "udp",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "tilt2",
      0
     ],
     "destination": [
      "udp",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "zoom0",
      0
     ],
     "destination": [
      "udp",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "zoom1",
      0
     ],
     "destination": [
      "udp",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "zoom2",
      0
     ],
     "destination": [
      "udp",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "tracking0",
      0
     ],
     "destination": [
      "udp",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "tracking1",
      0
     ],
     "destination": [
      "udp",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "autofocus0",
      0
     ],
     "destination": [
      "udp",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "autofocus1",
      0
     ],
     "destination": [
      "udp",
      0
     ]
    }
   }
  ]
 }
}