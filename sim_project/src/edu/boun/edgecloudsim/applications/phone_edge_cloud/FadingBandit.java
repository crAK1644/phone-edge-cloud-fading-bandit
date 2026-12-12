/* SPDX-License-Identifier: GPL-3.0-or-later */
package edu.boun.edgecloudsim.applications.phone_edge_cloud;

/**
 * Our learner (term_project/LOG.md D-7, D-8, D-9).
 *
 * Each phone keeps its own notebook with three lines: 0 = phone, 1 = edge, 2 = cloud.
 * A line holds a faded sum of scores and a faded count of notes; its average = sum / count.
 * Lower score is better (1.0 = this app's average task alone on the phone).
 * Choice uses the plain bandit's UCB formula (MultiArmedBanditHelper.runUCB) on the faded numbers.
 */
public class FadingBandit {
	public static final int PHONE = 0, EDGE = 1, CLOUD = 2;
	// Strength of the "unsure bonus". Default 0.1 = the tuned, frozen value (LOG.md D-13, C-18); -Dlearner.beta overrides it (C-12)
	static final double BETA = Double.parseDouble(System.getProperty("learner.beta", "0.1"));

	private final double halfLife;   // seconds; POSITIVE_INFINITY = no fading (ablation _NO_FADE)
	private final boolean usePages;  // false = one page for every place (ablation _NO_WIPE)
	private final double minTaskLength, maxTaskLength; // for the UCB bonus, as MultiArmedBanditHelper
	private final double[][] sum;    // [phone][door] faded score sum
	private final double[][] count;  // [phone][door] faded note count
	private final double[] lastTime; // [phone] time of the last fade
	private final int[] page;        // [phone] place (WLAN id) of the current page, -1 = none yet

	public FadingBandit(int numOfPhones, double halfLife, boolean usePages, double minTaskLength, double maxTaskLength) {
		this.halfLife = halfLife;
		this.usePages = usePages;
		this.minTaskLength = minTaskLength;
		this.maxTaskLength = maxTaskLength;
		sum = new double[numOfPhones][3];
		count = new double[numOfPhones][3];
		lastTime = new double[numOfPhones];
		page = new int[numOfPhones];
		java.util.Arrays.fill(page, -1);
	}

	/** Every note loses half its weight each halfLife seconds (D-7.6). */
	private void fade(int phone, double now) {
		double factor = Math.pow(2, -(now - lastTime[phone]) / halfLife); // halfLife = infinity gives 1
		for (int door = 0; door < 3; door++) {
			sum[phone][door] *= factor;
			count[phone][door] *= factor;
		}
		lastTime[phone] = now;
	}

	/** Picks a door for a task of this phone, sent from this place. */
	public int choose(int phone, int place, double taskLength, double now) {
		fade(phone, now);
		if (usePages && page[phone] != place) {
			// New place: new page, so the edge and cloud lines start empty; the phone line is kept (D-7.7)
			sum[phone][EDGE] = count[phone][EDGE] = 0;
			sum[phone][CLOUD] = count[phone][CLOUD] = 0;
			page[phone] = place;
		}

		double total = 0;
		for (int door = 0; door < 3; door++) {
			if (count[phone][door] == 0)
				return door; // a door the notebook knows nothing about is tried first (D-7.4)
			total += count[phone][door];
		}

		// ponytail: total floored at 1 so ln is never negative; under fading the total can drop below 1
		double normLength = Math.max(Math.min((taskLength - minTaskLength) / (maxTaskLength - minTaskLength), 1), 0);
		int best = 0;
		double bestValue = Double.MAX_VALUE;
		for (int door = 0; door < 3; door++) {
			double value = sum[phone][door] / count[phone][door]
					- Math.sqrt(BETA * (1 - normLength) * Math.log(Math.max(total, 1)) / count[phone][door]);
			if (value < bestValue) {
				bestValue = value;
				best = door;
			}
		}
		return best;
	}

	/** Writes one note: a success's score or the failure cost F (the caller decides which). */
	public void addNote(int phone, int door, int sentFromPlace, double score, double now) {
		fade(phone, now);
		if (usePages && door != PHONE && sentFromPlace != page[phone])
			return; // the note is about a place the phone has left; that page is gone (D-8)
		sum[phone][door] += score;
		count[phone][door] += 1;
	}

	/** Self-check: java -cp bin edu.boun.edgecloudsim.applications.phone_edge_cloud.FadingBandit */
	public static void main(String[] args) {
		FadingBandit b = new FadingBandit(1, 60, true, 8000, 20000);
		check(b.choose(0, 5, 8000, 0) == PHONE, "untried phone first");
		b.addNote(0, PHONE, 5, 1.0, 0);
		check(b.choose(0, 5, 8000, 1) == EDGE, "untried edge next");
		b.addNote(0, EDGE, 5, 0.5, 1);
		check(b.choose(0, 5, 8000, 2) == CLOUD, "untried cloud next");
		b.addNote(0, CLOUD, 5, 4.0, 2);
		check(b.choose(0, 5, 20000, 3) == EDGE, "longest task, no bonus: lowest average wins");
		check(Math.abs(b.count[0][PHONE] - Math.pow(2, -3.0 / 60)) < 1e-12, "fading halves weight every 60 s");
		check(b.choose(0, 6, 20000, 4) == EDGE && b.count[0][EDGE] == 0 && b.count[0][CLOUD] == 0 && b.count[0][PHONE] > 0,
				"moving wipes edge and cloud, keeps phone");
		b.addNote(0, CLOUD, 5, 9.0, 5);
		check(b.count[0][CLOUD] == 0, "late note from the old place is dropped");
		FadingBandit noWipe = new FadingBandit(1, Double.POSITIVE_INFINITY, false, 8000, 20000);
		noWipe.addNote(0, EDGE, 5, 2.0, 0);
		noWipe.choose(0, 6, 8000, 100);
		check(noWipe.count[0][EDGE] == 1, "no fading and no wipe keep the note");
		System.out.println("FadingBandit self-check passed");
	}

	private static void check(boolean ok, String what) {
		if (!ok) throw new AssertionError(what);
	}
}
