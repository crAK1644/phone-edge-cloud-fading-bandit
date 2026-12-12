/* SPDX-License-Identifier: GPL-3.0-or-later */
/*
 * Title:        EdgeCloudSim - Edge Orchestrator
 *
 * Description:
 * SampleEdgeOrchestrator offloads tasks to proper server
 * based on the applied scenario
 *
 * Licence:      GPL - http://www.gnu.org/copyleft/gpl.html
 * Copyright (c) 2022, Bogazici University, Istanbul, Turkey
 */

package edu.boun.edgecloudsim.applications.phone_edge_cloud;

import java.util.List;

import org.cloudbus.cloudsim.Host;
import org.cloudbus.cloudsim.UtilizationModelFull;
import org.cloudbus.cloudsim.Vm;
import org.cloudbus.cloudsim.core.CloudSim;
import org.cloudbus.cloudsim.core.SimEvent;

import edu.boun.edgecloudsim.cloud_server.CloudVM;
import edu.boun.edgecloudsim.core.SimManager;
import edu.boun.edgecloudsim.core.SimSettings;
import edu.boun.edgecloudsim.edge_orchestrator.EdgeOrchestrator;
import edu.boun.edgecloudsim.edge_server.EdgeVM;
import edu.boun.edgecloudsim.edge_client.CpuUtilizationModel_Custom;
import edu.boun.edgecloudsim.edge_client.mobile_processing_unit.MobileVM;
import edu.boun.edgecloudsim.edge_client.Task;
import edu.boun.edgecloudsim.network.NetworkModel;
import edu.boun.edgecloudsim.utils.SimLogger;
import edu.boun.edgecloudsim.utils.SimUtils;

/**
 * Responsibilities:
 * - Decide offloading target: own phone, generic edge datacenter or cloud
 * - Policies:
 *     NETWORK_BASED         : prefer cloud if estimated uplink WAN BW > 5 Mbps, else edge (tutorial3)
 *     UTILIZATION_BASED     : prefer cloud if overall edge utilization > 75%, else edge (tutorial3)
 *     MOBILE_UTIL_HEURISTIC : phone if its load < 75%, else edge (tutorial2)
 *     EDGE_UTIL_HEURISTIC   : edge if the local edge host's load < 90%, else phone (tutorial2)
 *     RANDOM                : 1/3 each door (ours; both tutorials split only two doors 50/50)
 * - VM selection (both cloud and edge): Least Loaded (pick VM with largest residual CPU capacity that fits)
 * - VM selection (phone): the phone's own VM, if the task fits (tutorial2)
 * Capacity definitions:
 *     requiredCapacity = predicted CPU % for task on VM type
 *     targetVmCapacity = 100 - current utilized CPU %
 * Returns null if no VM can host task (caller handles rejection).
 */
public class SampleEdgeOrchestrator extends EdgeOrchestrator {
	// numberOfHost cached to avoid repeated settings lookups
	private int numberOfHost; //used by load balancer

	// Our change: the two learners (term_project/LOG.md D-8). Door order for both: 0 phone, 1 edge, 2 cloud.
	private static final int[] DOORS = {SimSettings.MOBILE_DATACENTER_ID, SimSettings.GENERIC_EDGE_DEVICE_ID, SimSettings.CLOUD_DATACENTER_ID};
	private final int numOfMobileDevice;
	private MultiArmedBanditHelper plainBandit; // PLAIN_BANDIT: sample_app5's bandit, one notebook for all phones
	private FadingBandit fadingBandit;          // FADING_BANDIT and its ablation variants: ours, one notebook per phone
	private boolean isFading;
	private boolean learnFromFailures;          // false only for FADING_BANDIT_NO_FAIL
	private double failScore;                   // F (D-7.5)

	/**
	 * Creates a tutorial orchestrator.
	 *
	 * @param _policy orchestration-policy identifier
	 * @param _simScenario simulation-scenario identifier
	 * @param _numOfMobileDevice number of phones (our change: the fading bandit keeps one notebook per phone)
	 */
	public SampleEdgeOrchestrator(String _policy, String _simScenario, int _numOfMobileDevice) {
		super(_policy, _simScenario);
		numOfMobileDevice = _numOfMobileDevice;
	}

	@Override
	public void initialize() {
		// Cache total edge host count for iteration in getVmToOffload
		numberOfHost=SimSettings.getInstance().getNumOfEdgeHosts();

		// Our change: set up the learner this policy needs (LOG.md D-8)
		isFading = policy.matches("FADING_BANDIT(_NO_FADE|_NO_FAIL|_NO_WIPE)?");
		if(policy.equals("PLAIN_BANDIT") || isFading){
			// Shortest and longest average task length over the whole app table
			// (sample_app5 took the first and last app, which breaks with our app order)
			double minTaskLength = Double.MAX_VALUE, maxTaskLength = 0;
			for(double[] app : SimSettings.getInstance().getTaskLookUpTable()){
				minTaskLength = Math.min(minTaskLength, app[7]);
				maxTaskLength = Math.max(maxTaskLength, app[7]);
			}
			if(isFading){
				double halfLife = policy.endsWith("_NO_FADE") ? Double.POSITIVE_INFINITY
						: Double.parseDouble(System.getProperty("learner.h", "60"));
				failScore = Double.parseDouble(System.getProperty("learner.F", "4"));
				learnFromFailures = !policy.endsWith("_NO_FAIL");
				fadingBandit = new FadingBandit(numOfMobileDevice, halfLife, !policy.endsWith("_NO_WIPE"), minTaskLength, maxTaskLength);
				SimLogger.printLine("Learner " + policy + ": h=" + halfLife + " s, F=" + failScore
						+ ", BETA=" + FadingBandit.BETA + ", failures=" + learnFromFailures + ", pages per place=" + !policy.endsWith("_NO_WIPE"));
			}
			else{
				plainBandit = new MultiArmedBanditHelper(minTaskLength, maxTaskLength);
				SimLogger.printLine("Learner PLAIN_BANDIT: BETA=" + MultiArmedBanditHelper.BETA + ", task length range " + minTaskLength + "-" + maxTaskLength + " MI");
			}
		}
	}

	/** Selects edge or cloud execution from the estimated WAN bandwidth. */
	@Override
	public int getDeviceToOffload(Task task) {
		int result = 0;

		// Our change: tutorial3 computed the WAN probe and the edge average here for every policy;
		// they now sit inside the two rules that use them, so other policies' overhead is not inflated.
		if(policy.equals("NETWORK_BASED")){
			// Create a tiny dummy task (128 KB up/down ~ 1 Mbit total each way) to probe WAN delay
			// Used to estimate available WAN bandwidth = transferred_bits / delay
			// (Simplistic instantaneous probe; ignores contention dynamics)
			Task dummyTask = new Task(0, 0, 0, 0, 128, 128, new UtilizationModelFull(), new UtilizationModelFull(), new UtilizationModelFull());

			double wanDelay = SimManager.getInstance().getNetworkModel().getUploadDelay(task.getMobileDeviceId(),
					SimSettings.CLOUD_DATACENTER_ID, dummyTask /* 1 Mbit */);
			double wanBW = (wanDelay == 0) ? 0 : (1 / wanDelay); /* Mbps (since dummy payload ~1 Mbit) */

			// Threshold heuristic: if WAN > 5 Mbps offload to cloud else stay at edge
			if(wanBW > 5)
				result = SimSettings.CLOUD_DATACENTER_ID;
			else
				result = SimSettings.GENERIC_EDGE_DEVICE_ID;
		}
		else if(policy.equals("UTILIZATION_BASED")){
			// Aggregate edge utilization across all edge VMs (percentage basis)
			double edgeUtilization = SimManager.getInstance().getEdgeServerManager().getAvgUtilization();
			// If edge utilization exceeds 75%, divert load to cloud to prevent saturation
			double utilization = edgeUtilization;
			if(utilization > 75)
				result = SimSettings.CLOUD_DATACENTER_ID;
			else
				result = SimSettings.GENERIC_EDGE_DEVICE_ID;
		}
		else if(policy.equals("RANDOM")){
			// Our change: fair random split over all three doors (phone, edge, cloud), 1/3 each
			double randomNumber = SimUtils.getRandomDoubleNumber(0, 1);
			if(randomNumber < 1.0/3)
				result = SimSettings.MOBILE_DATACENTER_ID;
			else if(randomNumber < 2.0/3)
				result = SimSettings.GENERIC_EDGE_DEVICE_ID;
			else
				result = SimSettings.CLOUD_DATACENTER_ID;
		}
		else if(policy.equals("MOBILE_UTIL_HEURISTIC")){
			// tutorial2 rule: keep the task on the phone if the phone's load is below 75%, else edge
			SampleMobileServerManager smsm = (SampleMobileServerManager)SimManager.getInstance().getMobileServerManager();
			double mobileUtilization = smsm.getAvgHostUtilization(task.getMobileDeviceId());
			if(mobileUtilization < 75)
				result = SimSettings.MOBILE_DATACENTER_ID;
			else
				result = SimSettings.GENERIC_EDGE_DEVICE_ID;
		}
		else if(policy.equals("EDGE_UTIL_HEURISTIC")){
			// tutorial2 rule: edge if the host at the phone's own access point is below 90% load, else phone.
			// Host id == serving WLAN id, because each place has one host (edge_devices.xml).
			// Host load = mean of its VMs' loads, as in tutorial2's SampleEdgeServerManager.getAvgHostUtilization.
			// ponytail: the rule looks at the local host only; our edge door may still pick any host (D-3).
			int relatedHostId = SimManager.getInstance().getMobilityModel().getLocation(task.getMobileDeviceId(), CloudSim.clock()).getServingWlanId();
			List<EdgeVM> vmArray = SimManager.getInstance().getEdgeServerManager().getVmList(relatedHostId);
			double localEdgeUtilization = 0;
			for(int vmIndex=0; vmIndex<vmArray.size(); vmIndex++)
				localEdgeUtilization += vmArray.get(vmIndex).getCloudletScheduler().getTotalUtilizationOfCpu(CloudSim.clock());
			localEdgeUtilization /= vmArray.size();
			if(localEdgeUtilization < 90)
				result = SimSettings.GENERIC_EDGE_DEVICE_ID;
			else
				result = SimSettings.MOBILE_DATACENTER_ID;
		}
		else if(policy.equals("PLAIN_BANDIT")){
			// sample_app5's bandit (VehicularEdgeOrchestrator.java:268-289), ported to our three doors (LOG.md D-8)
			double taskLength = Math.max(1, task.getCloudletLength()); // length 0 read as 1 MI (D-8)
			if(!plainBandit.isInitialized()){
				// One pretend note per door: this first task's expected delay there.
				// ponytail: sample_app5 also swaps a zero delay for a maximum; the network is empty at the first task, so none is zero.
				NetworkModel networkModel = SimManager.getInstance().getNetworkModel();
				int phone = task.getMobileDeviceId();
				double[] expectedDelays = {
						taskLength / SimSettings.getInstance().getMipsForMobileVM(),
						networkModel.getUploadDelay(phone, SimSettings.GENERIC_EDGE_DEVICE_ID, task)
								+ networkModel.getDownloadDelay(SimSettings.GENERIC_EDGE_DEVICE_ID, phone, task)
								+ taskLength / SimManager.getInstance().getEdgeServerManager().getVmList(0).get(0).getMips(),
						networkModel.getUploadDelay(phone, SimSettings.CLOUD_DATACENTER_ID, task)
								+ networkModel.getDownloadDelay(SimSettings.CLOUD_DATACENTER_ID, phone, task)
								+ taskLength / SimSettings.getInstance().getMipsForCloudVM()
				};
				plainBandit.initialize(expectedDelays, taskLength);
			}
			result = DOORS[plainBandit.runUCB(taskLength)];
		}
		else if(isFading){
			// Our learner (LOG.md D-7, D-8): this phone's own notebook, page of its current place
			result = DOORS[fadingBandit.choose(task.getMobileDeviceId(), task.getSubmittedLocation().getServingWlanId(),
					task.getCloudletLength(), CloudSim.clock())];
		}
		else {
			// Unknown policy => configuration error
			SimLogger.printLine("Unknown edge orchestrator policy! Terminating simulation...");
			edu.boun.edgecloudsim.utils.SimUtils.terminateSimulation();
		}

		return result;
	}

	@Override
	public Vm getVmToOffload(Task task, int deviceId) {
		// Select VM with maximum residual capacity that can host predicted load (Least Loaded / WORST FIT)
		Vm selectedVM = null;

		if(deviceId == SimSettings.MOBILE_DATACENTER_ID){
			// Phone path (from tutorial2): the phone's single VM, if the task's claim fits in its free share
			List<MobileVM> vmArray = SimManager.getInstance().getMobileServerManager().getVmList(task.getMobileDeviceId());
			double requiredCapacity = ((CpuUtilizationModel_Custom)task.getUtilizationModelCpu()).predictUtilization(vmArray.get(0).getVmType());
			double targetVmCapacity = (double) 100 - vmArray.get(0).getCloudletScheduler().getTotalUtilizationOfCpu(CloudSim.clock());
			if (requiredCapacity <= targetVmCapacity)
				selectedVM = vmArray.get(0);
		}
		else if(deviceId == SimSettings.CLOUD_DATACENTER_ID){
			// Iterate all cloud hosts and VMs
			// Select a cloud VM with the least-loaded policy.
			double selectedVmCapacity = 0; //start with min value
			List<Host> list = SimManager.getInstance().getCloudServerManager().getDatacenter().getHostList();
			for (int hostIndex=0; hostIndex < list.size(); hostIndex++) {
				List<CloudVM> vmArray = SimManager.getInstance().getCloudServerManager().getVmList(hostIndex);
				for(int vmIndex=0; vmIndex<vmArray.size(); vmIndex++){
					// requiredCapacity: predicted CPU% for this VM type
					// targetVmCapacity: current free CPU% on the VM
					// Accept and update best if residual capacity larger
					double requiredCapacity = ((CpuUtilizationModel_Custom)task.getUtilizationModelCpu()).predictUtilization(vmArray.get(vmIndex).getVmType());
					double targetVmCapacity = (double)100 - vmArray.get(vmIndex).getCloudletScheduler().getTotalUtilizationOfCpu(CloudSim.clock());
					if(requiredCapacity <= targetVmCapacity && targetVmCapacity > selectedVmCapacity){
						selectedVM = vmArray.get(vmIndex);
						selectedVmCapacity = targetVmCapacity;
					}
	            }
			}
		}
		else if(deviceId == SimSettings.GENERIC_EDGE_DEVICE_ID){
			// Iterate all edge hosts and their VMs similarly
			// Select an edge VM with the least-loaded policy.
			double selectedVmCapacity = 0; //start with min value
			for(int hostIndex=0; hostIndex<numberOfHost; hostIndex++){
				List<EdgeVM> vmArray = SimManager.getInstance().getEdgeServerManager().getVmList(hostIndex);
				for(int vmIndex=0; vmIndex<vmArray.size(); vmIndex++){
					double requiredCapacity = ((CpuUtilizationModel_Custom)task.getUtilizationModelCpu()).predictUtilization(vmArray.get(vmIndex).getVmType());
					double targetVmCapacity = (double)100 - vmArray.get(vmIndex).getCloudletScheduler().getTotalUtilizationOfCpu(CloudSim.clock());
					if(requiredCapacity <= targetVmCapacity && targetVmCapacity > selectedVmCapacity){
						selectedVM = vmArray.get(vmIndex);
						selectedVmCapacity = targetVmCapacity;
					}
				}
			}
		}
		else{
			// Defensive: unexpected device id
			SimLogger.printLine("Unknown device id! The simulation has been terminated.");
			edu.boun.edgecloudsim.utils.SimUtils.terminateSimulation();
		}

		return selectedVM;
	}

	/**
	 * Our change (LOG.md D-7.3, D-8): the device manager reports every task that ends or is lost.
	 * Both learners hear exactly the same events; every other policy ignores them.
	 */
	public void taskFinished(Task task, boolean success) {
		double serviceTime = CloudSim.clock() - task.getCreationTime(); // same quantity SimLogger reports
		if(policy.equals("PLAIN_BANDIT")){
			// sample_app5 passes the service time on success and 0 on failure (VehicularEdgeOrchestrator.java:527,543)
			plainBandit.updateUCB(task, success ? serviceTime : 0);
		}
		else if(isFading && (success || learnFromFailures)){
			// Score 1.0 = this app's average task alone on the phone (D-9); a lost task costs F (D-7.5)
			double phoneAloneTime = SimSettings.getInstance().getTaskLookUpTable()[task.getTaskType()][7]
					/ SimSettings.getInstance().getMipsForMobileVM();
			double score = success ? serviceTime / phoneAloneTime : failScore;
			fadingBandit.addNote(task.getMobileDeviceId(), doorOf(task.getAssociatedDatacenterId()),
					task.getSubmittedLocation().getServingWlanId(), score, CloudSim.clock());
		}
	}

	private static int doorOf(int datacenterId) {
		for(int door=0; door<DOORS.length; door++)
			if(DOORS[door] == datacenterId)
				return door;
		throw new IllegalArgumentException("Unknown door: " + datacenterId);
	}

	@Override
	public void processEvent(SimEvent arg0) {
		// No asynchronous internal events required (stateless orchestrator)
		// No action is required for this event.
	}

	@Override
	public void shutdownEntity() {
		// No resources to release
		// No action is required for this event.
	}

	@Override
	public void startEntity() {
		// No startup scheduling needed
		// No action is required for this event.
	}

}
