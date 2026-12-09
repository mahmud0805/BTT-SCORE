import { readFile } from "node:fs/promises";
import { before, after, test } from "node:test";
import assert from "node:assert/strict";
import {
  initializeTestEnvironment,
  assertSucceeds,
  assertFails
} from "@firebase/rules-unit-testing";
import {
  collection, doc, getDoc, getDocs, query, where,
  setDoc, updateDoc, deleteDoc, serverTimestamp
} from "firebase/firestore";

let env;
before(async () => {
  env = await initializeTestEnvironment({
    projectId: "demo-btt-score",
    firestore: { rules: await readFile(new URL("../../firestore.rules", import.meta.url), "utf8") }
  });
  await env.withSecurityRulesDisabled(async context => {
    await setDoc(doc(context.firestore(), "matchRewardAdjustments", "owned"), {
      matchId: 10, playerId: 7, userUid: "player-1", xpDelta: 5, coinsDelta: 2,
      pendingXp: 0, pendingCoins: 0, oldRating: 60, newRating: 65,
      adjustedByUid: "admin-1", createdAt: new Date()
    });
  });
});
after(async () => { await env?.cleanup(); });

test("player can read own adjustment history", async () => {
  const db = env.authenticatedContext("player-1").firestore();
  await assertSucceeds(getDoc(doc(db, "matchRewardAdjustments", "owned")));
  await assertSucceeds(getDocs(query(collection(db, "matchRewardAdjustments"), where("userUid", "==", "player-1"))));
});

test("player cannot read another player's adjustment", async () => {
  const db = env.authenticatedContext("player-2").firestore();
  await assertFails(getDoc(doc(db, "matchRewardAdjustments", "owned")));
  await assertFails(getDocs(collection(db, "matchRewardAdjustments")));
});

test("player cannot create, edit, or delete audit records", async () => {
  const db = env.authenticatedContext("player-1").firestore();
  await assertFails(setDoc(doc(db, "matchRewardAdjustments", "player-write"), {
    matchId: 11, playerId: 7, userUid: "player-1", xpDelta: 1, coinsDelta: 1,
    pendingXp: 0, pendingCoins: 0, oldRating: 60, newRating: 61,
    adjustedByUid: "player-1", createdAt: serverTimestamp()
  }));
  await assertFails(updateDoc(doc(db, "matchRewardAdjustments", "owned"), { xpDelta: 99 }));
  await assertFails(deleteDoc(doc(db, "matchRewardAdjustments", "owned")));
});

test("authorized admin can read and create audit records, but cannot mutate existing ones", async () => {
  const db = env.authenticatedContext("admin-1", { admin: true }).firestore();
  await assertSucceeds(getDocs(collection(db, "matchRewardAdjustments")));
  await assertSucceeds(setDoc(doc(db, "matchRewardAdjustments", "admin-write"), {
    matchId: 12, playerId: 8, userUid: "player-3", xpDelta: -2, coinsDelta: -1,
    pendingXp: 0, pendingCoins: -4, oldRating: 70, newRating: 68,
    adjustedByUid: "admin-1", createdAt: serverTimestamp()
  }));
  await assertFails(updateDoc(doc(db, "matchRewardAdjustments", "owned"), { xpDelta: 0 }));
  await assertFails(deleteDoc(doc(db, "matchRewardAdjustments", "owned")));
});
