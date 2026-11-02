import http from "k6/http";
import { sleep } from "k6";

export const options = {
  scenarios: {
    changing_load: {
      executor: "ramping-vus",
      stages: [
        { duration: "30s", target: 5 },
        { duration: "45s", target: 18 },
        { duration: "25s", target: 55 },
        { duration: "40s", target: 16 },
        { duration: "25s", target: 70 },
        { duration: "45s", target: 8 }
      ]
    }
  }
};

export default function () {
  http.get("http://app:3000/");
  sleep(Math.random() * 0.6);
}

